"""
Agent workflow nodes: input guardrail, preference elicitation, retrieval,
recommendation drafting and the validated final response.

Every node that ends a turn puts a structured Response on its last AIMessage
(additional_kwargs["structured_response"]); the UI router reads it from there.
"""
from functools import lru_cache
import re
from typing import Any, Dict, List

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.prompts import RECOMMENDATION_SYSTEM_PROMPT
from src.agents.schemas import (
    ClarifyingQuestion,
    RecommendationItem,
    RecommendationResponse,
    Response,
)
from src.agents.services import USE_MOCK, get_llm
from src.agents.state import AgentState
from src.guardrails.input_guardrails import GENRE_PATTERN, validate_input
from src.guardrails.output_guardrails import validate_output
from src.rag.indexing import get_vectordb

GENRE_OPTIONS = ["Action", "Comedy", "Drama", "Sci-Fi", "Romance", "Animation"]
NO_RESULT_QUESTION = (
    "I couldn't find matching movies in the catalog. "
    "Could you try a different genre or fewer exclusions?"
)
CANDIDATES = 40  # fetched from the vector store, then filtered in code
DEFAULT_RESULTS = 10


# ---------- helpers ----------

def _last_user_message(state: AgentState) -> str:
    """Returns the text of the most recent user message, or an empty string."""
    for message in reversed(state["messages"]):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def _reply(response: Response) -> AIMessage:
    """AIMessage carrying the structured payload the UI router expects."""
    content = response.content
    text = content.summary if response.mode == "recommend" else content.question
    return AIMessage(content=text, additional_kwargs={"structured_response": response.model_dump()})


def _ask(question: str, options: List[str] | None = None) -> AIMessage:
    """A turn that waits for new user input (question, rejection, 'no result')."""
    return _reply(Response(mode="clarify", content=ClarifyingQuestion(question=question, options=options or [])))


# ---------- input guardrail ----------

def input_guardrail_node(state: AgentState) -> Dict[str, Any]:
    """
    Runs the input guardrail on the latest user message. A rejected input ends
    the turn before any retrieval or LLM call.
    """
    try:
        is_valid, message = validate_input(
            _last_user_message(state), is_movie_followup=bool(_movie_exclusions(state)[0])
        )
    except NotImplementedError:
        # TEMPORARY: remove once validate_input is merged into this branch.
        is_valid, message = True, ""

    if is_valid:
        return {"input_allowed": True}
    return {"input_allowed": False, "messages": [_ask(message)]}


# ---------- preferences ----------

NEGATION = r"(?:(?:don['’]t|do\s+not)\s+(?:like|want)|dislike|no|not|without|except|exclude|avoid|hate)"
TITLE_EXCLUSION = rf"\b(?:{NEGATION}|remove|skip|ohne|ausschliessen)\s+(?:also\s+)?"
EXCLUDED_GENRES_PATTERN = (
    rf"\b{NEGATION}\s+(?:any\s+)?{GENRE_PATTERN}"
    rf"(?:\s*(?:,\s*(?:(?:and|or|nor)\s+)?|\b(?:and|or|nor)\s+){GENRE_PATTERN})*"
)


def _movie_exclusions(state: AgentState) -> tuple[set[str], set[str], str]:
    """Resolve a list of excluded titles and genres against this chat."""
    request = _last_user_message(state).strip().casefold()

    ids_by_title: dict[str, set[str]] = {}
    for message in state["messages"]:
        if not isinstance(message, AIMessage):
            continue
        response = message.additional_kwargs.get("structured_response", {})
        if response.get("mode") != "recommend":
            continue
        for item in response["content"]["recommendations"]:
            title = item["title"].casefold()
            title_without_year = re.sub(r"\s+\(\d{4}\)$", "", title)
            for name in (title, title_without_year):
                ids_by_title.setdefault(name, set()).add(item["item_id"])
    if not ids_by_title:
        return set(), set(), request

    titles = "|".join(re.escape(title) for title in sorted(ids_by_title, key=len, reverse=True))
    entry = rf"""(?:["'“‘](?:{titles})["'”’]|{titles}|{GENRE_PATTERN})"""
    separator = r"\s*(?:,\s*(?:(?:and|or|nor)\s+)?|\b(?:and|or|nor)\s+)"
    entries = rf"{entry}(?:{separator}(?:{TITLE_EXCLUSION})?{entry})*"
    match = re.search(
        rf"{TITLE_EXCLUSION}(?P<titles>{entries})"
        rf"(?:\s+\({GENRE_PATTERN}\))?(?:,?\s+(?:too|as well|please))?"
        r"(?=$|[.!?;]|,\s|\s+(?:but|then)\s)",
        request,
    )
    if not match:
        match = re.search(
            rf"(?<!\w)(?P<titles>{entries})\s+"
            r"(?:(?:please|bitte|should be)\s+)?(?:exclude|excluded|ausschliessen)\b",
            request,
        )
    if not match:
        return set(), set(), request

    ids, genres = set(), set()
    for token in re.findall(entry, match.group("titles")):
        name = token.strip("\"'“”‘’")
        if name in ids_by_title:
            ids.update(ids_by_title[name])
        else:
            genres.add(name)
    return ids, genres, request[:match.start()] + " " + request[match.end():]


def extract_preferences(text: str) -> Dict[str, List[str]]:
    """
    TEMPORARY keyword-based extractor. Replace with an LLM call that uses
    PREFERENCE_ELICITATION_SYSTEM_PROMPT. Genres are stored in lower case.
    """
    lowered = text.lower()
    excluded = set()
    for match in re.finditer(EXCLUDED_GENRES_PATTERN, lowered):
        excluded.update(re.findall(GENRE_PATTERN, match.group()))
    mentioned = set(re.findall(GENRE_PATTERN, lowered))
    return {
        "categories": sorted(mentioned - excluded),
        "excluded_categories": sorted(excluded),
    }


def merge_preferences(current: Dict[str, Any], extracted: Dict[str, List[str]]) -> Dict[str, Any]:
    """Applies the correction rules in code, so the LLM cannot silently drop constraints."""
    categories = list(current.get("categories", []))
    excluded = list(current.get("excluded_categories", []))

    if extracted["categories"]:
        categories = list(extracted["categories"])  # a new genre replaces the old one
    for genre in extracted["excluded_categories"]:
        if genre not in excluded:
            excluded.append(genre)  # exclusions accumulate
    excluded = [g for g in excluded if g not in extracted["categories"]]  # asking again cancels it
    categories = [g for g in categories if g not in excluded]

    return {**current, "categories": categories, "excluded_categories": excluded}


def preference_elicitation_node(state: AgentState) -> Dict[str, Any]:
    """
    Updates structured preferences, then decides: no genre known -> ask ONE
    clarifying question with options and end the turn; otherwise retrieve.
    """
    current = state.get("user_preferences") or {}
    excluded_movie_ids, excluded_genres, remaining_request = _movie_exclusions(state)
    extracted = extract_preferences(remaining_request)
    extracted["excluded_categories"] = sorted(set(extracted["excluded_categories"]) | excluded_genres)
    preferences = merge_preferences(current, extracted)
    if excluded_movie_ids:
        preferences["excluded_movie_ids"] = sorted(
            set(current.get("excluded_movie_ids", [])) | excluded_movie_ids
        )

    if not preferences.get("categories"):
        return {
            "user_preferences": preferences,
            "next_step": "clarify",
            "messages": [_ask("Which genre would you like to watch?", GENRE_OPTIONS)],
        }
    return {"user_preferences": preferences, "next_step": "retrieve"}


# ---------- retrieval ----------

def _document_to_item(doc) -> Dict[str, Any]:
    """
    Document -> item dict. Metadata from the indexing step:
    movie_id, title, genres as "Action, Comedy", optional year.
    """
    metadata = doc.metadata or {}
    genres = [g.strip() for g in str(metadata.get("genres", "")).split(",") if g.strip()]
    return {
        "item_id": str(metadata.get("movie_id", "")),
        "title": metadata.get("title", ""),
        "genres": genres,
        "year": metadata.get("year"),
    }


def retrieval_node(state: AgentState) -> Dict[str, Any]:
    """
    Vector search for the wanted genres. The genre and exclusion rules are then
    enforced in code, not left to the similarity ranking or the LLM.
    """
    preferences = state.get("user_preferences") or {}
    wanted = {g.lower() for g in preferences.get("categories", [])}
    excluded = {g.lower() for g in preferences.get("excluded_categories", [])}
    excluded_movie_ids = set(preferences.get("excluded_movie_ids", []))
    if not wanted:
        return {"retrieved_items": []}

    docs = get_vectordb().similarity_search("Genres: " + ", ".join(sorted(wanted)), k=CANDIDATES)

    items = []
    for doc in docs:
        item = _document_to_item(doc)
        genres = {g.lower() for g in item["genres"]}
        if (
            item["item_id"]
            and item["item_id"] not in excluded_movie_ids
            and genres & wanted
            and not genres & excluded
        ):
            items.append(item)
    return {"retrieved_items": items}


# ---------- recommendation (draft only) ----------

def _build_evidence(items: List[Dict[str, Any]]) -> str:
    return "\n".join(f"ID {i['item_id']}: {i['title']} | Genres: {', '.join(i['genres'])}" for i in items)


def _requested_count(state: AgentState) -> int:
    match = re.search(
        rf"\b([1-9][0-9]?)\s+(?:more\s+)?(?={GENRE_PATTERN}|movies?\b|films?\b|recommendations?\b)",
        _last_user_message(state).casefold(),
    )
    return int(match.group(1)) if match else DEFAULT_RESULTS


def _mock_recommendations(items: List[Dict[str, Any]], preferences: Dict[str, Any], top_n: int = DEFAULT_RESULTS) -> RecommendationResponse:
    """Deterministic stand-in for the LLM (spends no prompts). Ranks by genre overlap."""
    wanted = {c.lower() for c in preferences.get("categories", [])}

    def overlap(item):
        return [g for g in item["genres"] if g.lower() in wanted]

    ranked = sorted(items, key=lambda i: len(overlap(i)), reverse=True)
    recommendations = [
        RecommendationItem(
            item_id=item["item_id"],
            title=item["title"],
            description="Genres: " + ", ".join(item["genres"]),
            explanation=f"Matches your interest in {', '.join(overlap(item))}; "
                        f"the catalog lists its genres as {', '.join(item['genres'])}.",
        )
        for item in ranked[:top_n]
    ]
    return RecommendationResponse(recommendations=recommendations, summary="[MOCK] Top catalog matches.")


@lru_cache(maxsize=1)
def _recommendation_chain():
    prompt = ChatPromptTemplate.from_messages([
        ("system", RECOMMENDATION_SYSTEM_PROMPT),
        ("human", "{request}"),
    ])
    return prompt | get_llm().with_structured_output(RecommendationResponse)


def recommendation_node(state: AgentState) -> Dict[str, Any]:
    """
    Produces DRAFT recommendations from the retrieved items. Nothing is shown
    to the user here; finalize_response_node validates the draft first.
    """
    items = state.get("retrieved_items") or []
    if not items:
        return {"draft_recommendations": []}  # no evidence: never invent items

    preferences = state.get("user_preferences") or {}
    count = min(_requested_count(state), len(items))
    if USE_MOCK:
        response = _mock_recommendations(items, preferences, top_n=count)
    else:
        response = _recommendation_chain().invoke({
            "preferences": preferences,
            "evidence": _build_evidence(items),
            "request": _last_user_message(state),
            "count": count,
        })
    return {"draft_recommendations": [r.model_dump() for r in response.recommendations]}


# ---------- output guardrail + final response ----------

def _summary(preferences: Dict[str, Any], count: int) -> str:
    """Built in code, so it cannot contain invented claims."""
    text = f"Here are {count} picks from the catalog for your interest in {', '.join(preferences.get('categories', []))}"
    excluded = ", ".join(preferences.get("excluded_categories", []))
    return text + (f" (without {excluded})." if excluded else ".")


def finalize_response_node(state: AgentState) -> Dict[str, Any]:
    """
    Publication boundary. The draft is shown only if every item_id was actually
    retrieved (no invented or duplicate items) and the output guardrail agrees.
    Titles and genres in the payload come from the catalog, never from the LLM.
    """
    items = state.get("retrieved_items") or []
    by_id = {item["item_id"]: item for item in items}
    drafts = state.get("draft_recommendations") or []

    ids = [d.get("item_id") for d in drafts]
    grounded = bool(drafts) and len(ids) == len(set(ids)) and all(i in by_id for i in ids)
    if not grounded:
        return {"draft_recommendations": [], "messages": [_ask(NO_RESULT_QUESTION)]}

    recommendations = [
        RecommendationItem(
            item_id=d["item_id"],
            title=by_id[d["item_id"]]["title"],
            description="Genres: " + ", ".join(by_id[d["item_id"]]["genres"]),
            explanation=d.get("explanation", ""),
        )
        for d in drafts[:_requested_count(state)]
    ]

    text = "\n".join(f"{r.title}: {r.explanation}" for r in recommendations)
    docs = [Document(page_content=i["title"], metadata={"title": i["title"], "item_id": i["item_id"]}) for i in items]
    is_valid, _ = validate_output(text, docs)
    if not is_valid:
        return {"draft_recommendations": [], "messages": [_ask(NO_RESULT_QUESTION)]}

    summary = _summary(state.get("user_preferences") or {}, len(recommendations))
    return {"messages": [_reply(Response(
        mode="recommend",
        content=RecommendationResponse(recommendations=recommendations, summary=summary),
    ))]}
