"""
LangGraph graph construction and compilation stub.

NOTE: The graph construction below is an example structure. You are free to
design your own graph topology (e.g. single-agent, multi-agent, router-based, or hierarchical),
define custom nodes and conditional edges, and choose your state persistence strategy.
"""

from typing import Optional
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from src.agents.nodes import preference_elicitation_node, input_guardrail_node, recommendation_node, finalize_response_node, retrieval_node
from src.agents.state import AgentState


def create_agent(checkpointer: Optional[BaseCheckpointSaver] = None):
    """
    Constructs and compiles the LangGraph Recommender StateGraph.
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
    builder.add_edge("guardrails", "elicit_preferences")
    builder.add_edge("elicit_preferences", "retrieve")
    builder.add_edge("retrieve", "recommend")
    builder.add_edge("recommend", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=checkpointer)
