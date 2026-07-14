"""Visual workflow execution engine."""

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from agents.graph import AgentOrchestrator
from core.exceptions import WorkflowExecutionError
from core.logging import get_logger
from models.workflow import Execution, ExecutionStatus, ExecutionStep, Workflow
from rag.engine import RAGEngine
from services.llm_service import LLMMessage, LLMService

logger = get_logger(__name__)

NODE_HANDLERS = {
    "agent": "_execute_agent_node",
    "llm": "_execute_llm_node",
    "condition": "_execute_condition_node",
    "loop": "_execute_loop_node",
    "webhook": "_execute_webhook_node",
    "api": "_execute_api_node",
    "human_approval": "_execute_approval_node",
    "database": "_execute_database_node",
}


class WorkflowEngine:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.llm = LLMService()
        self.orchestrator = AgentOrchestrator()

    async def execute(self, execution: Execution, workflow: Workflow) -> Execution:
        execution.status = ExecutionStatus.RUNNING
        execution.started_at = datetime.now(UTC)
        await self.db.flush()

        definition = workflow.definition
        nodes = {n["id"]: n for n in definition.get("nodes", [])}
        edges = definition.get("edges", [])

        adjacency: dict[str, list[str]] = {node_id: [] for node_id in nodes}
        for edge in edges:
            adjacency[edge["source"]].append(edge["target"])

        start_nodes = [
            nid for nid, node in nodes.items()
            if node.get("type") == "trigger" or not any(
                e["target"] == nid for e in edges
            )
        ]
        if not start_nodes:
            start_nodes = [definition["nodes"][0]["id"]] if definition.get("nodes") else []

        context = dict(execution.input_data or {})
        visited: set[str] = set()

        try:
            for start_id in start_nodes:
                await self._traverse(start_id, nodes, adjacency, context, execution, visited)

            execution.status = ExecutionStatus.COMPLETED
            execution.output_data = context
            execution.completed_at = datetime.now(UTC)
            if execution.started_at:
                delta = execution.completed_at - execution.started_at
                execution.duration_ms = int(delta.total_seconds() * 1000)

        except Exception as exc:
            execution.status = ExecutionStatus.FAILED
            execution.error_message = str(exc)
            execution.completed_at = datetime.now(UTC)
            logger.error("workflow_execution_failed", error=str(exc))
            raise WorkflowExecutionError(str(exc)) from exc

        return execution

    async def _traverse(
        self,
        node_id: str,
        nodes: dict,
        adjacency: dict[str, list[str]],
        context: dict,
        execution: Execution,
        visited: set[str],
    ) -> None:
        if node_id in visited:
            return
        visited.add(node_id)

        node = nodes.get(node_id)
        if not node:
            return

        execution.current_node = node_id
        step = ExecutionStep(
            execution_id=execution.id,
            node_id=node_id,
            node_type=node.get("type", "unknown"),
            agent_type=node.get("data", {}).get("agentType"),
            status=ExecutionStatus.RUNNING,
            input_data={"context_keys": list(context.keys())},
            started_at=datetime.now(UTC),
        )
        self.db.add(step)
        await self.db.flush()

        try:
            node_type = node.get("type", "")
            handler_name = NODE_HANDLERS.get(node_type)
            if handler_name:
                handler = getattr(self, handler_name)
                output = await handler(node, context, execution)
                context.update(output or {})
            elif node_type == "trigger":
                pass

            step.status = ExecutionStatus.COMPLETED
            step.output_data = {"context_keys": list(context.keys())}
            step.completed_at = datetime.now(UTC)
            if step.started_at:
                delta = step.completed_at - step.started_at
                step.duration_ms = int(delta.total_seconds() * 1000)

        except Exception as exc:
            step.status = ExecutionStatus.FAILED
            step.error_message = str(exc)
            step.completed_at = datetime.now(UTC)
            raise

        next_nodes = adjacency.get(node_id, [])
        if node.get("type") == "condition":
            condition_result = context.get(f"{node_id}_result", True)
            next_nodes = [next_nodes[0]] if condition_result and next_nodes else next_nodes[1:]

        for next_id in next_nodes:
            await self._traverse(next_id, nodes, adjacency, context, execution, visited)

    async def _execute_agent_node(
        self, node: dict, context: dict, execution: Execution
    ) -> dict:
        data = node.get("data", {})
        agent_type = data.get("agentType", "research")
        task = data.get("task", "") or context.get("task", "")

        if "{context}" in task:
            task = task.format(**context)

        knowledge_context = ""
        kb_id = data.get("knowledgeBaseId")
        if kb_id:
            rag = RAGEngine(self.db)
            result = await rag.query(task, UUID(kb_id), top_k=3)
            knowledge_context = result.get("answer", "")

        if agent_type == "supervisor" or data.get("useOrchestrator"):
            result = await self.orchestrator.execute_task(task, context, knowledge_context)
            return {"agent_result": result["result"], "agents_used": result["agents_used"]}

        from agents.nodes import AgentNode
        from agents.state import AgentState

        state: AgentState = {
            "messages": [],
            "task": task,
            "plan": [],
            "current_agent": agent_type,
            "agents_used": [],
            "context": context,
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
            "max_iterations": 10,
            "error": None,
        }

        node_executor = AgentNode(agent_type)
        result = await node_executor.execute(state)
        execution.tokens_used += result.get("tokens_used", 0)
        return {"agent_result": result.get("results", {}).get(agent_type, "")}

    async def _execute_llm_node(self, node: dict, context: dict, execution: Execution) -> dict:
        data = node.get("data", {})
        prompt = data.get("prompt", "")
        if "{context}" in prompt:
            prompt = prompt.format(**context)

        messages = [
            LLMMessage(role="system", content=data.get("systemPrompt", "You are a helpful assistant.")),
            LLMMessage(role="user", content=prompt),
        ]
        response = await self.llm.complete(
            messages,
            provider=data.get("provider"),
            model=data.get("model"),
            temperature=data.get("temperature", 0.7),
            json_mode=data.get("jsonMode", False),
        )
        execution.tokens_used += response.total_tokens
        execution.cost_usd = (execution.cost_usd or 0) + response.cost_usd
        return {"llm_result": response.content}

    async def _execute_condition_node(self, node: dict, context: dict, execution: Execution) -> dict:
        data = node.get("data", {})
        condition = data.get("condition", "")
        field = data.get("field", "")
        operator = data.get("operator", "equals")
        value = data.get("value", "")

        actual = context.get(field, "")
        result = False

        if operator == "equals":
            result = str(actual) == str(value)
        elif operator == "contains":
            result = str(value) in str(actual)
        elif operator == "greater_than":
            result = float(actual) > float(value)
        elif operator == "llm":
            response = await self.llm.complete([
                LLMMessage(role="system", content="Evaluate the condition. Respond with true or false only."),
                LLMMessage(role="user", content=f"Condition: {condition}\nContext: {context}"),
            ], temperature=0)
            result = "true" in response.content.lower()

        return {f"{node['id']}_result": result}

    async def _execute_loop_node(self, node: dict, context: dict, execution: Execution) -> dict:
        data = node.get("data", {})
        items = context.get(data.get("itemsField", "items"), [])
        max_iterations = data.get("maxIterations", 10)
        results = []

        for i, item in enumerate(items[:max_iterations]):
            context[f"loop_item"] = item
            context[f"loop_index"] = i
            results.append(item)

        return {"loop_results": results}

    async def _execute_webhook_node(self, node: dict, context: dict, execution: Execution) -> dict:
        import httpx

        data = node.get("data", {})
        url = data.get("url", "")
        method = data.get("method", "POST").upper()
        headers = data.get("headers", {})
        body = data.get("body", context)

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(method, url, json=body, headers=headers)
            return {"webhook_status": response.status_code, "webhook_response": response.text[:2000]}

    async def _execute_api_node(self, node: dict, context: dict, execution: Execution) -> dict:
        return await self._execute_webhook_node(node, context, execution)

    async def _execute_approval_node(self, node: dict, context: dict, execution: Execution) -> dict:
        execution.status = ExecutionStatus.WAITING_APPROVAL
        await self.db.flush()
        timeout = node.get("data", {}).get("timeout", 3600)
        await asyncio.sleep(min(timeout, 5))
        execution.status = ExecutionStatus.RUNNING
        return {"approval_status": "auto_approved"}

    async def _execute_database_node(self, node: dict, context: dict, execution: Execution) -> dict:
        data = node.get("data", {})
        query = data.get("query", "")
        if "{context}" in query:
            query = query.format(**context)

        from sqlalchemy import text

        result = await self.db.execute(text(query))
        rows = [dict(row._mapping) for row in result.fetchall()]
        return {"database_results": rows}
