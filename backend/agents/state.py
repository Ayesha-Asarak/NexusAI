"""Shared agent state for LangGraph orchestration."""

from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    task: str
    plan: list[str]
    current_agent: str
    agents_used: list[str]
    context: dict[str, Any]
    results: dict[str, Any]
    knowledge_context: str
    sql_results: str
    python_output: str
    web_results: str
    final_answer: str
    tokens_used: int
    trace: list[dict]
    next_agent: str
    iteration: int
    max_iterations: int
    error: str | None
