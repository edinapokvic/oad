"""
LangGraph graph construction and compilation.

Flow: guardrails -> elicit_preferences -> retrieve -> recommend -> finalize.
A rejected input or a missing genre ends the turn early, so no retrieval or
LLM call is made for them. The checkpointer keeps the state per thread_id.
"""

from typing import Optional

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from src.agents.nodes import (
    finalize_response_node,
    input_guardrail_node,
    preference_elicitation_node,
    recommendation_node,
    retrieval_node,
)
from src.agents.state import AgentState


def route_after_guardrails(state: AgentState) -> str:
    return "elicit_preferences" if state.get("input_allowed", True) else END


def route_after_elicitation(state: AgentState) -> str:
    return "retrieve" if state.get("next_step") == "retrieve" else END


def create_agent(checkpointer: Optional[BaseCheckpointSaver] = None):
    """
    Builds and compiles the recommender graph. Create it ONCE and reuse it,
    so the MemorySaver keeps the sessions; use a different thread_id per session.
    """
    if checkpointer is None:
        checkpointer = MemorySaver()

    builder = StateGraph(AgentState)
    builder.add_node("guardrails", input_guardrail_node)
    builder.add_node("elicit_preferences", preference_elicitation_node)
    builder.add_node("retrieve", retrieval_node)
    builder.add_node("recommend", recommendation_node)
    builder.add_node("finalize", finalize_response_node)

    builder.add_edge(START, "guardrails")
    builder.add_conditional_edges(
        "guardrails", route_after_guardrails,
        {"elicit_preferences": "elicit_preferences", END: END},
    )
    builder.add_conditional_edges(
        "elicit_preferences", route_after_elicitation,
        {"retrieve": "retrieve", END: END},
    )
    builder.add_edge("retrieve", "recommend")
    builder.add_edge("recommend", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=checkpointer)