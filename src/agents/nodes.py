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


def recommendation_node(state: AgentState) -> Dict[str, Any]:
    """
    Example node stub: Retrieves grounded catalog items via RAG and formats recommendations with explanations.

    NOTE: This is an example node. You can rename, remove, split, or adapt this function.
    TODO: Implement catalog retrieval and recommendation generation logic.
    """
    raise NotImplementedError("TODO: Implement recommendation_node (or replace with custom node)")
