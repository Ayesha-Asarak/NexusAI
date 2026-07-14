"""Organization and multi-tenancy models."""

import uuid

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base, TimestampMixin, UUIDMixin


class Organization(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    plan: Mapped[str] = mapped_column(String(50), default="free")
    settings: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    token_limit: Mapped[int] = mapped_column(Integer, default=1_000_000)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)

    members: Mapped[list["User"]] = relationship(back_populates="organization")
    knowledge_bases: Mapped[list["KnowledgeBase"]] = relationship(back_populates="organization")
    workflows: Mapped[list["Workflow"]] = relationship(back_populates="organization")


from models.knowledge import KnowledgeBase  # noqa: E402
from models.user import User  # noqa: E402
from models.workflow import Workflow  # noqa: E402
