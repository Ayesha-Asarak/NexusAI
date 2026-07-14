"""Agent configuration models."""

import enum
import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base, TimestampMixin, UUIDMixin


class AgentType(str, enum.Enum):
    PLANNER = "planner"
    SUPERVISOR = "supervisor"
    RESEARCH = "research"
    RAG = "rag"
    SQL = "sql"
    DATA_ANALYST = "data_analyst"
    PYTHON = "python"
    WEB_SEARCH = "web_search"
    EMAIL = "email"
    REPORT = "report"
    DOCUMENTATION = "documentation"
    QA = "qa"
    SECURITY = "security"
    CODE_REVIEWER = "code_reviewer"


class AgentConfig(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "agent_configs"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    agent_type: Mapped[AgentType] = mapped_column(Enum(AgentType), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(50), default="openai")
    llm_model: Mapped[str] = mapped_column(String(100), default="gpt-4o")
    temperature: Mapped[float] = mapped_column(default=0.7)
    max_tokens: Mapped[int] = mapped_column(default=4096)
    tools: Mapped[list | None] = mapped_column(JSONB, default=list)
    config: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)

    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
