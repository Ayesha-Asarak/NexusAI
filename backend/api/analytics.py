"""Analytics and admin API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from core.dependencies import CurrentUser, DbSession, require_role
from models.user import AuditLog, User, UserRole
from schemas import AnalyticsOverview, DailyMetric, PaginatedResponse, UserResponse
from services.business_services import AnalyticsService

router = APIRouter(tags=["Analytics & Admin"])


@router.get("/analytics/overview", response_model=AnalyticsOverview)
async def analytics_overview(current_user: CurrentUser, db: DbSession) -> AnalyticsOverview:
    service = AnalyticsService(db)
    data = await service.get_overview(current_user.organization_id)
    return AnalyticsOverview(**data)


@router.get("/analytics/daily", response_model=list[DailyMetric])
async def daily_metrics(
    current_user: CurrentUser,
    db: DbSession,
    days: int = Query(30, ge=1, le=90),
) -> list[DailyMetric]:
    from datetime import date, timedelta

    from models.analytics import DailyAnalytics

    start_date = date.today() - timedelta(days=days)
    result = await db.execute(
        select(DailyAnalytics)
        .where(
            DailyAnalytics.organization_id == current_user.organization_id,
            DailyAnalytics.date >= start_date,
        )
        .order_by(DailyAnalytics.date)
    )
    metrics = result.scalars().all()
    return [
        DailyMetric(
            date=m.date.isoformat(),
            executions=m.total_executions,
            tokens=m.total_tokens,
            cost=m.total_cost_usd,
        )
        for m in metrics
    ]


admin_router = APIRouter(prefix="/admin", tags=["Admin"])


@admin_router.get("/users", response_model=PaginatedResponse)
async def admin_list_users(
    db: DbSession,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    from repositories.user_repository import UserRepository

    repo = UserRepository(db)
    skip = (page - 1) * page_size
    users = await repo.get_all(skip, page_size)
    total = await repo.count()
    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@admin_router.get("/audit-logs", response_model=PaginatedResponse)
async def admin_audit_logs(
    db: DbSession,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> PaginatedResponse:
    skip = (page - 1) * page_size
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).offset(skip).limit(page_size)
    )
    logs = list(result.scalars().all())
    return PaginatedResponse(
        items=[
            {
                "id": str(log.id),
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        total=len(logs),
        page=page,
        page_size=page_size,
        pages=1,
    )
