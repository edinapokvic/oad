"""
Agent state schema definition for the LangGraph recommender workflow.

NOTE: The state definition below is an illustrative example. You are free
to extend, rename, or customize the fields in AgentState (or use custom Pydantic/dataclass models)
to suit your specific multi-turn dialogue, retrieval, and guardrail requirements.
"""

from typing import Annotated, Any, Dict, List, Literal, Sequence, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    user_preferences: Dict[str, Any]
    retrieved_items: List[Dict[str, Any]]
    draft_recommendations: List[Dict[str, Any]]  # pre-guardrail draft, not shown to user
    input_allowed: bool  # input guardrail verdict; the graph ends early when False
    next_step: Literal["clarify", "retrieve"]  # routing decision of the elicitation node