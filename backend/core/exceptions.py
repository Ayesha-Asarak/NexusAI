"""Custom application exceptions."""

from typing import Any


class NexusAIError(Exception):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(NexusAIError):
    pass


class AuthenticationError(NexusAIError):
    pass


class AuthorizationError(NexusAIError):
    pass


class ValidationError(NexusAIError):
    pass


class LLMProviderError(NexusAIError):
    pass


class RAGError(NexusAIError):
    pass


class WorkflowExecutionError(NexusAIError):
    pass


class AgentExecutionError(NexusAIError):
    pass
