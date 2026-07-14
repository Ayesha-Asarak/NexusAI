"""Workflow repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.workflow import Execution, Workflow, WorkflowStatus
from repositories.base_repository import BaseRepository


class WorkflowRepository(BaseRepository[Workflow]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Workflow)

    async def get_by_organization(
        self, organization_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Workflow]:
        result = await self.session.execute(
            select(Workflow)
            .where(Workflow.organization_id == organization_id)
            .order_by(Workflow.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_organization(self, organization_id: UUID) -> int:
        from sqlalchemy import func

        result = await self.session.execute(
            select(func.count())
            .select_from(Workflow)
            .where(Workflow.organization_id == organization_id)
        )
        return result.scalar_one()

    async def count_active(self, organization_id: UUID) -> int:
        from sqlalchemy import func

        result = await self.session.execute(
            select(func.count())
            .select_from(Workflow)
            .where(
                Workflow.organization_id == organization_id,
                Workflow.status == WorkflowStatus.ACTIVE,
            )
        )
        return result.scalar_one()


class ExecutionRepository(BaseRepository[Execution]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Execution)

    async def get_by_workflow(
        self, workflow_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Execution]:
        result = await self.session.execute(
            select(Execution)
            .where(Execution.workflow_id == workflow_id)
            .order_by(Execution.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Execution]:
        result = await self.session.execute(
            select(Execution)
            .where(Execution.user_id == user_id)
            .order_by(Execution.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
