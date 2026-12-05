"""
Example LangGraph workflow node stubs.

NOTE: The node functions below (e.g. elicitation, recommendation, guardrails)
are provided purely as illustrative examples. You are encouraged to extend,
rename, split, replace, or add new node functions to match their specific
agentic architecture and workflow design.
"""
import re
import csv
from typing import Any, Dict, List
from pathlib import Path
from functools import lru_cache
from src.utils import config

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.prompts import RECOMMENDATION_SYSTEM_PROMPT
from src.agents.schemas import Response, RecommendationResponse, RecommendationItem, ClarifyingQuestion
from src.agents.services import USE_MOCK, get_llm, search_catalog
from src.agents.state import AgentState
from src.guardrails.input_guardrails import validate_input
from src.rag.indexing import get_vectordb

def _last_user_message(state: AgentState) -> str:
    """Returns the text of the most recent user message, or an empty string."""
    for message in reversed(state["messages"]):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def input_guardrail_node(state: AgentState) -> Dict[str, Any]:
    """
    Runs the input guardrail on the latest user message.

    Valid input: sets input_allowed=True and the graph continues.
    Invalid input: sets input_allowed=False and adds the rejection message,
    so the graph can end before any retrieval or LLM call happens.
    """
    user_query = _last_user_message(state)

    try:
        is_valid, message = validate_input(user_query)
    except NotImplementedError:
        # TEMPORARY: the real guardrail is not written yet. 
        # TODO: Remove this fallback once validate_input is implemented.
        is_valid, message = True, ""

    if is_valid:
        return {"input_allowed": True}
    return {"input_allowed": False, "messages": [AIMessage(content=message)]}

KNOWN_GENRES = [
    "Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "IMAX",
    "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western",
]
NEGATION = r"(?:no|not|without|except|exclude|avoid|hate)"


def extract_preferences(text: str) -> Dict[str, List[str]]:
    """
    TEMPORARY keyword-based extractor. Replace with an LLM call that uses
    PREFERENCE_ELICITATION_SYSTEM_PROMPT once LLMDuckt is connected.
    """
    lowered = text.lower()
    wanted, excluded = [], []
    for genre in KNOWN_GENRES:
        genre_lower = genre.lower()
        name = re.escape(genre_lower)
        if re.search(rf"\b{NEGATION}\s+(?:any\s+)?{name}\b", lowered):
            excluded.append(genre_lower)
        elif re.search(rf"\b{name}\b", lowered):
            wanted.append(genre_lower)
    return {"categories": wanted, "excluded_categories": excluded}


def merge_preferences(current: Dict[str, Any], extracted: Dict[str, List[str]]) -> Dict[str, Any]:
    """Applies the correction rules. Done in code so the LLM cannot silently drop constraints."""
    categories = list(current.get("categories", []))
    excluded = list(current.get("excluded_categories", []))

    if extracted["categories"]:
        categories = list(extracted["categories"])  # a new genre replaces the old one
    for genre in extracted["excluded_categories"]:
        if genre not in excluded:
            excluded.append(genre)  # exclusions accumulate
    # asking for a genre again cancels an earlier exclusion of it
    excluded = [g for g in excluded if g not in extracted["categories"]]
    categories = [g for g in categories if g not in excluded]

    return {**current, "categories": categories, "excluded_categories": excluded}


def preference_elicitation_node(state: AgentState) -> Dict[str, Any]:
    """
    Updates structured preferences from the latest user message, then decides:
    no genre known -> ask ONE clarifying question and end the turn;
    genre known -> continue to retrieval.
    """
    current = state.get("user_preferences") or {}
    extracted = extract_preferences(_last_user_message(state))
    preferences = merge_preferences(current, extracted)

    if not preferences["categories"]:
        question = "Which genre would you like to watch? For example: Comedy, Action or Animation."
        return {
            "user_preferences": preferences,
            "next_step": "clarify",
            "messages": [AIMessage(content=question)],
        }
    return {"user_preferences": preferences, "next_step": "retrieve"}


def retrieval_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieves candidate movies from the Chroma vector store based on
    current user preferences and the latest message.
    """
    preferences = state.get("user_preferences") or {}

    if not preferences.get("categories") and not preferences.get("key_attributes"):
        return {"retrieved_items": []}

    query_text = _build_retrieval_query(preferences, _last_user_message(state))

    vectordb = get_vectordb()

    docs = vectordb.similarity_search(query_text, k=10)

    items = [_document_to_item(doc) for doc in docs]
    return {"retrieved_items": items}


def _build_retrieval_query(preferences: Dict[str, Any], last_message: str) -> str:
    parts = []
    if preferences.get("categories"):
        parts.append("Genres: " + ", ".join(preferences["categories"]))
    if preferences.get("key_attributes"):
        attrs = ", ".join(f"{k}={v}" for k, v in preferences["key_attributes"].items())
        parts.append("Attributes: " + attrs)
    if last_message:
        parts.append(last_message)
    return " | ".join(parts)


def _document_to_item(doc) -> Dict[str, Any]:
    """
    Converts a LangChain Document (as produced by _build_document during
    indexing) into the dict shape recommendation_node/_build_evidence expect.
    Adjust the metadata keys below to match what _build_document actually sets.
    """
    metadata = doc.metadata or {}
    return {
        "item_id": str(metadata.get("movieId", metadata.get("id", ""))),
        "title": metadata.get("title", ""),
        "description": doc.page_content,
        "categories": metadata.get("genres", "").lower(),
    }


def _build_evidence(items: List[Dict[str, Any]]) -> str:
    return "\n".join(
        f"ID {i['item_id']}: {i['title']} | Genres: {', '.join(i['genres'])}" for i in items
    )


@lru_cache(maxsize=1)
def _load_movielens_items() -> List[Dict[str, Any]]:
    """
    Loads MovieLens movies.csv into the same item shape _mock_recommendations expects:
    {"item_id": ..., "title": ..., "genres": [...]}
    """
    items = []
    with open(config.RAW_DATA_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            genres_raw = row["genres"]
            if genres_raw == "(no genres listed)":
                continue
            items.append({
                "item_id": row["movieId"],
                "title": row["title"],
                "genres": genres_raw.split("|"),
            })
    return items


def _mock_recommendations(items: List[Dict[str, Any]], preferences: Dict[str, Any], top_n: int = 3) -> RecommendationResponse:
    """Deterministic stand-in for the LLM (spends no prompts). Ranks retrieved items by genre/category overlap."""
    wanted = {c.strip().lower() for c in preferences.get("categories", [])}

    scored = []
    for item in items:
        raw_categories = item.get("categories", "")
        categories = [c.strip() for c in raw_categories.split(",") if c.strip()]
        if not categories:
            continue
        matched = [c for c in categories if c in wanted]
        if not matched:
            continue
        scored.append((len(matched), matched, item))

    scored.sort(key=lambda x: x[0], reverse=True)

    recommendations = []
    for _, matched, item in scored[:top_n]:
        categories = [c.strip() for c in item.get("categories", "").split(",") if c.strip()]
        recommendations.append(RecommendationItem(
            item_id=item["item_id"],
            title=item["title"],
            description=item.get("description", ""),
            explanation=f"Matches your interest in {', '.join(matched)}; "
                        f"the catalog lists its genres as {', '.join(categories)}.",
        ))
    return RecommendationResponse(recommendations=recommendations, summary="[MOCK] Top catalog matches.")


def recommendation_node(state: AgentState) -> Dict[str, Any]:
    """
    Produces DRAFT recommendations from the retrieved items. Nothing is shown
    to the user here; the output guardrail validates the draft first.
    """
    items = (state.get("retrieved_items") or [])[:5]
    if not items:
        return {"draft_recommendations": []}  # no evidence: never invent items

    preferences = state.get("user_preferences") or {}
    if USE_MOCK:
        response = _mock_recommendations(items, preferences)
    else:
        prompt = ChatPromptTemplate.from_messages([
            ("system", RECOMMENDATION_SYSTEM_PROMPT),
            ("human", "{request}"),
        ])
        chain = prompt | get_llm().with_structured_output(RecommendationResponse)
        response = chain.invoke({
            "preferences": preferences,
            "evidence": _build_evidence(items),
            "request": _last_user_message(state),
        })
    return {"draft_recommendations": [r.model_dump() for r in response.recommendations]}


def finalize_response_node(state: AgentState) -> Dict[str, Any]:
    drafts = state.get("draft_recommendations") or []

    if not drafts:
        clarify = ClarifyingQuestion(
            question="Could you tell me a bit more about what you're in the mood for?",
            options=[],
        )
        response = Response(mode="clarify", content=clarify)
    else:
        rec_response = RecommendationResponse(
            recommendations=[RecommendationItem(**d) for d in drafts],
            summary="Here's what I'd recommend based on what you've told me so far.",
        )
        response = Response(mode="recommend", content=rec_response)

    ai_message = AIMessage(
        content=response.content.summary if response.mode == "recommend" else response.content.question,
        additional_kwargs={"structured_response": response.model_dump()},
    )
    return {"messages": [ai_message]}