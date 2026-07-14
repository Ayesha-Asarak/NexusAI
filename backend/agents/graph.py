"""LangGraph multi-agent orchestration graph."""

from langgraph.graph import END, StateGraph

from agents.nodes import (
    code_reviewer_node,
    data_analyst_node,
    documentation_node,
    email_node,
    finish_node,
    planner_node,
    python_node,
    qa_node,
    rag_node,
    report_node,
    research_node,
    route_supervisor,
    security_node,
    sql_node,
    supervisor_node,
    web_search_node,
)
from agents.state import AgentState
from core.logging import get_logger

logger = get_logger(__name__)


def build_agent_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("research", research_node)
    graph.add_node("rag", rag_node)
    graph.add_node("sql", sql_node)
    graph.add_node("data_analyst", data_analyst_node)
    graph.add_node("python", python_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("email", email_node)
    graph.add_node("report", report_node)
    graph.add_node("documentation", documentation_node)
    graph.add_node("qa", qa_node)
    graph.add_node("security", security_node)
    graph.add_node("code_reviewer", code_reviewer_node)
    graph.add_node("finish", finish_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "supervisor")

    agent_nodes = [
        "research", "rag", "sql", "data_analyst", "python", "web_search",
        "email", "report", "documentation", "qa", "security", "code_reviewer",
    ]
    for node in agent_nodes:
        graph.add_edge(node, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {node: node for node in agent_nodes} | {"finish": "finish"},
    )

    graph.add_edge("finish", END)

    return graph


_compiled_graph = None


def get_agent_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_agent_graph().compile()
    return _compiled_graph


class AgentOrchestrator:
    async def execute_task(
        self,
        task: str,
        context: dict | None = None,
        knowledge_context: str = "",
        max_iterations: int = 10,
    ) -> dict:
        graph = get_agent_graph()

        initial_state: AgentState = {
            "messages": [],
            "task": task,
            "plan": [],
            "current_agent": "",
            "agents_used": [],
            "context": context or {},
            "results": {},
            "knowledge_context": knowledge_context,
            "sql_results": "",
            "python_output": "",
            "web_results": "",
            "final_answer": "",
            "tokens_used": 0,
            "trace": [],
            "next_agent": "",
            "iteration": 0,
            "max_iterations": max_iterations,
            "error": None,
        }

        result = await graph.ainvoke(initial_state)

        return {
            "result": result.get("final_answer", ""),
            "agents_used": result.get("agents_used", []),
            "plan": result.get("plan", []),
            "trace": result.get("trace", []),
            "tokens_used": result.get("tokens_used", 0),
            "results": result.get("results", {}),
        }
