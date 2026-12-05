"""
Example LangGraph workflow node stubs.

NOTE: The node functions below (e.g. elicitation, recommendation, guardrails)
are provided purely as illustrative examples. You are encouraged to extend,
rename, split, replace, or add new node functions to match their specific
agentic architecture and workflow design.
"""
import re
from typing import Any, Dict, List

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.prompts import RECOMMENDATION_SYSTEM_PROMPT
from src.agents.schemas import RecommendationItem, RecommendationResponse
from src.agents.services import USE_MOCK, get_llm, search_catalog
from src.agents.state import AgentState
from src.guardrails.input_guardrails import validate_input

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
        # TEMPORARY: the real guardrail is not written yet. Remove this
        # fallback once validate_input is implemented.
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
        name = re.escape(genre.lower())
        if re.search(rf"\b{NEGATION}\s+(?:any\s+)?{name}\b", lowered):
            excluded.append(genre)
        elif re.search(rf"\b{name}\b", lowered):
            wanted.append(genre)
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
    """Searches the catalog; genre and exclusion rules are enforced in code, not by the LLM."""
    preferences = state.get("user_preferences") or {}
    return {"retrieved_items": search_catalog(preferences)}


def _build_evidence(items: List[Dict[str, Any]]) -> str:
    return "\n".join(
        f"ID {i['item_id']}: {i['title']} | Genres: {', '.join(i['genres'])}" for i in items
    )


def _mock_recommendations(items: List[Dict[str, Any]], preferences: Dict[str, Any]) -> RecommendationResponse:
    """Deterministic stand-in for the LLM (spends no prompts)."""
    wanted = preferences.get("categories", [])
    recommendations = []
    for item in items[:3]:
        matched = [g for g in item["genres"] if g in wanted]
        recommendations.append(RecommendationItem(
            item_id=item["item_id"],
            title=item["title"],
            description="Genres: " + ", ".join(item["genres"]),
            explanation=f"Matches your interest in {', '.join(matched)}; "
                        f"the catalog lists its genres as {', '.join(item['genres'])}.",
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