"""Memory management: short-term, long-term, conversation, vector, entity."""

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from database.redis import RedisCache
from services.llm_service import LLMMessage, LLMService

cache = RedisCache(prefix="memory")


class MemoryManager:
    def __init__(self, llm_service: LLMService | None = None) -> None:
        self.llm = llm_service or LLMService()

    async def store_short_term(
        self, session_id: str, key: str, value: Any, ttl: int = 3600
    ) -> None:
        await cache.set(f"st:{session_id}:{key}", value, ttl=ttl)

    async def get_short_term(self, session_id: str, key: str) -> Any | None:
        return await cache.get(f"st:{session_id}:{key}")

    async def store_conversation(
        self, session_id: str, role: str, content: str, max_messages: int = 50
    ) -> None:
        key = f"conv:{session_id}"
        history = await cache.get(key) or []
        history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now(UTC).isoformat(),
        })
        if len(history) > max_messages:
            history = history[-max_messages:]
        await cache.set(key, history, ttl=86400)

    async def get_conversation(self, session_id: str) -> list[dict]:
        return await cache.get(f"conv:{session_id}") or []

    async def store_long_term(
        self, user_id: UUID, memory_type: str, content: str, metadata: dict | None = None
    ) -> None:
        key = f"lt:{user_id}:{memory_type}"
        memories = await cache.get(key) or []
        memories.append({
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now(UTC).isoformat(),
        })
        await cache.set(key, memories, ttl=604800)

    async def get_long_term(self, user_id: UUID, memory_type: str) -> list[dict]:
        return await cache.get(f"lt:{user_id}:{memory_type}") or []

    async def extract_entities(self, text: str) -> list[dict]:
        response = await self.llm.complete([
            LLMMessage(
                role="system",
                content=(
                    "Extract named entities from the text. Return JSON array with "
                    "objects containing: name, type (person/organization/location/date/other), value"
                ),
            ),
            LLMMessage(role="user", content=text),
        ], json_mode=True, temperature=0)

        try:
            return json.loads(response.content)
        except json.JSONDecodeError:
            return []

    async def store_entity(self, session_id: str, entities: list[dict]) -> None:
        key = f"entity:{session_id}"
        existing = await cache.get(key) or []
        existing.extend(entities)
        await cache.set(key, existing, ttl=86400)

    async def get_entities(self, session_id: str) -> list[dict]:
        return await cache.get(f"entity:{session_id}") or []

    async def summarize_conversation(self, session_id: str) -> str:
        history = await self.get_conversation(session_id)
        if not history:
            return ""

        conversation = "\n".join(f"{m['role']}: {m['content']}" for m in history[-20:])
        response = await self.llm.complete([
            LLMMessage(
                role="system",
                content="Summarize this conversation concisely, preserving key facts and decisions.",
            ),
            LLMMessage(role="user", content=conversation),
        ], temperature=0.3)
        return response.content
