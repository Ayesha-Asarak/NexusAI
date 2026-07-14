"""Unified LLM provider abstraction supporting multiple AI providers."""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import tiktoken
from tenacity import retry, stop_after_attempt, wait_exponential

from core.config import get_settings
from core.exceptions import LLMProviderError
from core.logging import get_logger

logger = get_logger(__name__)


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    DEEPSEEK = "deepseek"
    GROQ = "groq"
    MISTRAL = "mistral"


@dataclass
class LLMMessage:
    role: str
    content: str | list[dict]
    name: str | None = None


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0
    tool_calls: list[dict] = field(default_factory=list)
    finish_reason: str | None = None


@dataclass
class LLMRequest:
    messages: list[LLMMessage]
    model: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = False
    json_mode: bool = False
    tools: list[dict] | None = None
    response_format: dict | None = None


COST_PER_1K_TOKENS: dict[str, dict[str, float]] = {
    "gpt-4o": {"input": 0.0025, "output": 0.01},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
    "gemini-1.5-pro": {"input": 0.00125, "output": 0.005},
    "deepseek-chat": {"input": 0.00014, "output": 0.00028},
    "llama-3.3-70b-versatile": {"input": 0.00059, "output": 0.00079},
    "mistral-large-latest": {"input": 0.002, "output": 0.006},
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = COST_PER_1K_TOKENS.get(model, {"input": 0.001, "output": 0.002})
    return (prompt_tokens / 1000 * rates["input"]) + (completion_tokens / 1000 * rates["output"])


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


class BaseLLMProvider(ABC):
    provider_name: LLMProvider

    @abstractmethod
    async def complete(self, request: LLMRequest) -> LLMResponse:
        pass

    @abstractmethod
    async def stream(self, request: LLMRequest) -> AsyncGenerator[str, None]:
        pass

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        pass


class OpenAIProvider(BaseLLMProvider):
    provider_name = LLMProvider.OPENAI

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        settings = get_settings()
        if not settings.openai_api_key:
            raise LLMProviderError("OpenAI API key not configured")
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.settings = settings

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def complete(self, request: LLMRequest) -> LLMResponse:
        import time

        start = time.monotonic()
        model = request.model or self.settings.default_llm_model

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.tools:
            kwargs["tools"] = request.tools
        if request.json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self.client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        latency = int((time.monotonic() - start) * 1000)

        usage = response.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0

        return LLMResponse(
            content=choice.message.content or "",
            provider=self.provider_name.value,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost_usd=calculate_cost(model, prompt_tokens, completion_tokens),
            latency_ms=latency,
            tool_calls=[tc.model_dump() for tc in (choice.message.tool_calls or [])],
            finish_reason=choice.finish_reason,
        )

    async def stream(self, request: LLMRequest) -> AsyncGenerator[str, None]:
        model = request.model or self.settings.default_llm_model
        stream = await self.client.chat.completions.create(
            model=model,
            messages=[{"role": m.role, "content": m.content} for m in request.messages],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def embed(self, texts: list[str]) -> list[list[float]]:
        response = await self.client.embeddings.create(
            model=self.settings.embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]


class AnthropicProvider(BaseLLMProvider):
    provider_name = LLMProvider.ANTHROPIC

    def __init__(self) -> None:
        from anthropic import AsyncAnthropic

        settings = get_settings()
        if not settings.anthropic_api_key:
            raise LLMProviderError("Anthropic API key not configured")
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.settings = settings

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def complete(self, request: LLMRequest) -> LLMResponse:
        import time

        start = time.monotonic()
        model = request.model or "claude-3-5-sonnet-20241022"

        system_msg = next((m.content for m in request.messages if m.role == "system"), None)
        user_messages = [
            {"role": m.role, "content": m.content}
            for m in request.messages
            if m.role != "system"
        ]

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": user_messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if system_msg:
            kwargs["system"] = system_msg

        response = await self.client.messages.create(**kwargs)
        latency = int((time.monotonic() - start) * 1000)

        content = ""
        for block in response.content:
            if hasattr(block, "text"):
                content += block.text

        return LLMResponse(
            content=content,
            provider=self.provider_name.value,
            model=model,
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            cost_usd=calculate_cost(model, response.usage.input_tokens, response.usage.output_tokens),
            latency_ms=latency,
            finish_reason=response.stop_reason,
        )

    async def stream(self, request: LLMRequest) -> AsyncGenerator[str, None]:
        model = request.model or "claude-3-5-sonnet-20241022"
        user_messages = [
            {"role": m.role, "content": m.content}
            for m in request.messages
            if m.role != "system"
        ]
        async with self.client.messages.stream(
            model=model,
            messages=user_messages,
            max_tokens=request.max_tokens,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def embed(self, texts: list[str]) -> list[list[float]]:
        openai = OpenAIProvider()
        return await openai.embed(texts)


class GeminiProvider(BaseLLMProvider):
    provider_name = LLMProvider.GEMINI

    def __init__(self) -> None:
        import google.generativeai as genai

        settings = get_settings()
        if not settings.google_api_key:
            raise LLMProviderError("Google API key not configured")
        genai.configure(api_key=settings.google_api_key)
        self.genai = genai
        self.settings = settings

    async def complete(self, request: LLMRequest) -> LLMResponse:
        import time

        start = time.monotonic()
        model_name = request.model or "gemini-1.5-pro"
        model = self.genai.GenerativeModel(model_name)

        prompt = "\n".join(
            f"{m.role}: {m.content}" for m in request.messages if isinstance(m.content, str)
        )
        response = await model.generate_content_async(prompt)
        latency = int((time.monotonic() - start) * 1000)

        content = response.text if response.text else ""
        tokens = count_tokens(prompt + content)

        return LLMResponse(
            content=content,
            provider=self.provider_name.value,
            model=model_name,
            prompt_tokens=count_tokens(prompt),
            completion_tokens=count_tokens(content),
            total_tokens=tokens,
            cost_usd=calculate_cost(model_name, count_tokens(prompt), count_tokens(content)),
            latency_ms=latency,
        )

    async def stream(self, request: LLMRequest) -> AsyncGenerator[str, None]:
        model_name = request.model or "gemini-1.5-pro"
        model = self.genai.GenerativeModel(model_name)
        prompt = "\n".join(
            f"{m.role}: {m.content}" for m in request.messages if isinstance(m.content, str)
        )
        response = await model.generate_content_async(prompt, stream=True)
        async for chunk in response:
            if chunk.text:
                yield chunk.text

    async def embed(self, texts: list[str]) -> list[list[float]]:
        result = await self.genai.embed_content_async(
            model="models/text-embedding-004",
            content=texts,
        )
        if isinstance(result["embedding"], list) and isinstance(result["embedding"][0], float):
            return [result["embedding"]]
        return result["embedding"]


class GroqProvider(OpenAIProvider):
    provider_name = LLMProvider.GROQ

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        settings = get_settings()
        if not settings.groq_api_key:
            raise LLMProviderError("Groq API key not configured")
        self.client = AsyncOpenAI(
            api_key=settings.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        self.settings = settings


class DeepSeekProvider(OpenAIProvider):
    provider_name = LLMProvider.DEEPSEEK

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        settings = get_settings()
        if not settings.deepseek_api_key:
            raise LLMProviderError("DeepSeek API key not configured")
        self.client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url="https://api.deepseek.com",
        )
        self.settings = settings


class MistralProvider(OpenAIProvider):
    provider_name = LLMProvider.MISTRAL

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        settings = get_settings()
        if not settings.mistral_api_key:
            raise LLMProviderError("Mistral API key not configured")
        self.client = AsyncOpenAI(
            api_key=settings.mistral_api_key,
            base_url="https://api.mistral.ai/v1",
        )
        self.settings = settings


class LLMService:
    _providers: dict[str, BaseLLMProvider] = {}

    @classmethod
    def get_provider(cls, provider: str | LLMProvider) -> BaseLLMProvider:
        provider_key = provider.value if isinstance(provider, LLMProvider) else provider

        if provider_key not in cls._providers:
            provider_map: dict[str, type[BaseLLMProvider]] = {
                "openai": OpenAIProvider,
                "anthropic": AnthropicProvider,
                "gemini": GeminiProvider,
                "groq": GroqProvider,
                "deepseek": DeepSeekProvider,
                "mistral": MistralProvider,
            }
            provider_class = provider_map.get(provider_key)
            if not provider_class:
                raise LLMProviderError(f"Unknown provider: {provider_key}")
            cls._providers[provider_key] = provider_class()

        return cls._providers[provider_key]

    async def complete(
        self,
        messages: list[LLMMessage],
        provider: str | None = None,
        model: str | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        settings = get_settings()
        provider_name = provider or settings.default_llm_provider
        llm = self.get_provider(provider_name)
        request = LLMRequest(messages=messages, model=model, **kwargs)
        return await llm.complete(request)

    async def stream(
        self,
        messages: list[LLMMessage],
        provider: str | None = None,
        model: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        settings = get_settings()
        provider_name = provider or settings.default_llm_provider
        llm = self.get_provider(provider_name)
        request = LLMRequest(messages=messages, model=model, stream=True, **kwargs)
        async for chunk in llm.stream(request):
            yield chunk

    async def embed(
        self,
        texts: list[str],
        provider: str | None = None,
    ) -> list[list[float]]:
        settings = get_settings()
        provider_name = provider or settings.embedding_provider
        llm = self.get_provider(provider_name)
        return await llm.embed(texts)
