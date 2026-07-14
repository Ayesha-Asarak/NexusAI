"""Individual agent node implementations."""

import json
from typing import Any

from agents.prompts import AGENT_PROMPTS
from agents.state import AgentState
from core.logging import get_logger
from services.llm_service import LLMMessage, LLMService

logger = get_logger(__name__)


class AgentNode:
    def __init__(self, agent_type: str, llm_service: LLMService | None = None) -> None:
        self.agent_type = agent_type
        self.llm = llm_service or LLMService()
        self.system_prompt = AGENT_PROMPTS.get(agent_type, "")

    async def execute(self, state: AgentState) -> dict[str, Any]:
        import time

        start = time.monotonic()

        try:
            result = await self._run(state)
            duration = int((time.monotonic() - start) * 1000)

            trace_entry = {
                "agent": self.agent_type,
                "status": "completed",
                "duration_ms": duration,
                "tokens": result.get("tokens_used", 0),
            }

            agents_used = list(state.get("agents_used", []))
            if self.agent_type not in agents_used:
                agents_used.append(self.agent_type)

            results = dict(state.get("results", {}))
            results[self.agent_type] = result.get("output", "")

            return {
                "current_agent": self.agent_type,
                "agents_used": agents_used,
                "results": results,
                "tokens_used": state.get("tokens_used", 0) + result.get("tokens_used", 0),
                "trace": state.get("trace", []) + [trace_entry],
                **result.get("state_updates", {}),
            }
        except Exception as exc:
            logger.error("agent_execution_failed", agent=self.agent_type, error=str(exc))
            return {
                "error": f"{self.agent_type}: {str(exc)}",
                "trace": state.get("trace", []) + [{
                    "agent": self.agent_type,
                    "status": "failed",
                    "error": str(exc),
                }],
            }

    async def _run(self, state: AgentState) -> dict[str, Any]:
        task = state.get("task", "")
        context = state.get("context", {})
        knowledge_context = state.get("knowledge_context", "")

        user_content = f"Task: {task}"
        if context:
            user_content += f"\n\nContext: {json.dumps(context, default=str)}"
        if knowledge_context and self.agent_type == "rag":
            user_content += f"\n\nKnowledge Base Context:\n{knowledge_context}"
        if state.get("results"):
            user_content += f"\n\nPrevious Results: {json.dumps(state['results'], default=str)}"

        messages = [
            LLMMessage(role="system", content=self.system_prompt),
            LLMMessage(role="user", content=user_content),
        ]

        response = await self.llm.complete(messages, temperature=0.3)

        state_updates: dict[str, Any] = {}
        output = response.content

        if self.agent_type == "planner":
            try:
                plan_data = json.loads(response.content)
                state_updates["plan"] = plan_data.get("plan", [])
            except json.JSONDecodeError:
                state_updates["plan"] = [response.content]

        if self.agent_type in ("report", "documentation", "qa"):
            state_updates["final_answer"] = output

        return {
            "output": output,
            "tokens_used": response.total_tokens,
            "state_updates": state_updates,
        }


async def planner_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("planner").execute(state)


async def research_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("research").execute(state)


async def rag_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("rag").execute(state)


async def sql_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("sql").execute(state)


async def data_analyst_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("data_analyst").execute(state)


async def python_node(state: AgentState) -> dict[str, Any]:
    node = AgentNode("python")
    result = await node.execute(state)

    if result.get("results", {}).get("python"):
        code_output = await _execute_python_sandbox(result["results"]["python"])
        result["python_output"] = code_output

    return result


async def web_search_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("web_search").execute(state)


async def email_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("email").execute(state)


async def report_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("report").execute(state)


async def documentation_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("documentation").execute(state)


async def qa_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("qa").execute(state)


async def security_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("security").execute(state)


async def code_reviewer_node(state: AgentState) -> dict[str, Any]:
    return await AgentNode("code_reviewer").execute(state)


async def supervisor_node(state: AgentState) -> dict[str, Any]:
    from agents.prompts import SUPERVISOR_PROMPT

    llm = LLMService()
    prompt = SUPERVISOR_PROMPT.format(
        plan=state.get("plan", []),
        agents_used=state.get("agents_used", []),
        results=state.get("results", {}),
        iteration=state.get("iteration", 0),
        max_iterations=state.get("max_iterations", 10),
    )

    response = await llm.complete([
        LLMMessage(role="system", content=prompt),
        LLMMessage(role="user", content=f"Task: {state.get('task', '')}"),
    ], temperature=0.1)

    next_agent = response.content.strip().lower().replace('"', "")
    iteration = state.get("iteration", 0) + 1

    return {
        "next_agent": next_agent,
        "iteration": iteration,
        "current_agent": "supervisor",
        "tokens_used": state.get("tokens_used", 0) + response.total_tokens,
        "trace": state.get("trace", []) + [{
            "agent": "supervisor",
            "decision": next_agent,
            "iteration": iteration,
        }],
    }


def route_supervisor(state: AgentState) -> str:
    next_agent = state.get("next_agent", "FINISH")
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 10)

    if next_agent == "FINISH" or iteration >= max_iterations or state.get("error"):
        return "finish"

    agent_routes = {
        "planner": "planner",
        "research": "research",
        "rag": "rag",
        "sql": "sql",
        "data_analyst": "data_analyst",
        "python": "python",
        "web_search": "web_search",
        "email": "email",
        "report": "report",
        "documentation": "documentation",
        "qa": "qa",
        "security": "security",
        "code_reviewer": "code_reviewer",
    }

    return agent_routes.get(next_agent, "finish")


async def finish_node(state: AgentState) -> dict[str, Any]:
    final = state.get("final_answer")
    if not final and state.get("results"):
        final = state["results"].get("report") or state["results"].get("qa") or ""
        if not final:
            final = "\n\n".join(
                f"**{agent}**: {output[:500]}"
                for agent, output in state["results"].items()
            )

    return {"final_answer": final or "Task completed."}


async def _execute_python_sandbox(code: str) -> str:
    import io
    import sys
    from contextlib import redirect_stdout, redirect_stderr

    restricted_globals = {
        "__builtins__": {
            "print": print, "len": len, "range": range, "str": str, "int": int,
            "float": float, "list": list, "dict": dict, "tuple": tuple, "set": set,
            "bool": bool, "sum": sum, "min": min, "max": max, "sorted": sorted,
            "enumerate": enumerate, "zip": zip, "map": map, "filter": filter,
            "abs": abs, "round": round, "isinstance": isinstance,
        },
    }

    stdout = io.StringIO()
    stderr = io.StringIO()

    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exec(code, restricted_globals, {})
        output = stdout.getvalue()
        errors = stderr.getvalue()
        return output + (f"\nErrors: {errors}" if errors else "")
    except Exception as exc:
        return f"Execution error: {exc}"
