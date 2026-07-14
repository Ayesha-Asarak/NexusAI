"""AI observability: prompt logs, traces, evaluations."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from database.mongodb import get_mongodb
from core.logging import get_logger

logger = get_logger(__name__)


class ObservabilityService:
    async def log_prompt(
        self,
        provider: str,
        model: str,
        prompt: str,
        response: str,
        tokens: dict[str, int],
        latency_ms: int,
        agent_type: str | None = None,
        execution_id: UUID | None = None,
        metadata: dict | None = None,
    ) -> None:
        try:
            db = await get_mongodb()
            await db.prompt_logs.insert_one({
                "provider": provider,
                "model": model,
                "prompt": prompt[:5000],
                "response": response[:5000],
                "tokens": tokens,
                "latency_ms": latency_ms,
                "agent_type": agent_type,
                "execution_id": str(execution_id) if execution_id else None,
                "metadata": metadata or {},
                "timestamp": datetime.now(UTC),
            })
        except Exception as exc:
            logger.warning("observability_log_failed", error=str(exc))

    async def log_agent_trace(
        self,
        execution_id: UUID,
        agent_type: str,
        input_data: dict,
        output_data: dict,
        duration_ms: int,
        status: str,
    ) -> None:
        try:
            db = await get_mongodb()
            await db.agent_traces.insert_one({
                "execution_id": str(execution_id),
                "agent_type": agent_type,
                "input": input_data,
                "output": output_data,
                "duration_ms": duration_ms,
                "status": status,
                "timestamp": datetime.now(UTC),
            })
        except Exception as exc:
            logger.warning("agent_trace_log_failed", error=str(exc))

    async def get_execution_traces(self, execution_id: UUID) -> list[dict[str, Any]]:
        db = await get_mongodb()
        cursor = db.agent_traces.find({"execution_id": str(execution_id)})
        return await cursor.to_list(length=100)

    async def evaluate_response(
        self, prompt: str, response: str, criteria: list[str]
    ) -> dict[str, Any]:
        from services.llm_service import LLMMessage, LLMService

        llm = LLMService()
        criteria_text = "\n".join(f"- {c}" for c in criteria)
        eval_response = await llm.complete([
            LLMMessage(
                role="system",
                content=(
                    "Evaluate the AI response against the criteria. "
                    "Return JSON with: score (0-10), passed (bool), feedback (str), criteria_scores (dict)"
                ),
            ),
            LLMMessage(
                role="user",
                content=f"Prompt: {prompt}\nResponse: {response}\nCriteria:\n{criteria_text}",
            ),
        ], json_mode=True, temperature=0)

        import json
        try:
            return json.loads(eval_response.content)
        except json.JSONDecodeError:
            return {"score": 0, "passed": False, "feedback": eval_response.content}
