"""Analytics aggregation models."""

import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base, TimestampMixin, UUIDMixin


class DailyAnalytics(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "daily_analytics"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    total_executions: Mapped[int] = mapped_column(Integer, default=0)
    successful_executions: Mapped[int] = mapped_column(Integer, default=0)
    failed_executions: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_cost_usd: Mapped[float] = mapped_column(default=0.0)
    avg_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agent_breakdown: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    provider_breakdown: Mapped[dict | None] = mapped_column(JSONB, default=dict)


class SystemHealth(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "system_health"

    service: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[dict | None] = mapped_column(JSONB, default=dict)
