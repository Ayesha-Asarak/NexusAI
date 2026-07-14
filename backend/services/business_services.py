"""Business services layer."""

import os
import secrets
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.exceptions import AuthenticationError, NotFoundError, ValidationError
from core.security import create_access_token, create_refresh_token, get_password_hash, verify_password
from models.knowledge import Document, DocumentStatus, KnowledgeBase
from models.organization import Organization
from models.user import APIKey, User, UserRole
from models.workflow import Execution, ExecutionStatus, Workflow, WorkflowStatus
from repositories.knowledge_repository import DocumentRepository, KnowledgeBaseRepository
from repositories.organization_repository import OrganizationRepository
from repositories.user_repository import UserRepository
from repositories.workflow_repository import ExecutionRepository, WorkflowRepository


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.user_repo = UserRepository(db)
        self.org_repo = OrganizationRepository(db)
        self.db = db

    async def register(
        self, email: str, password: str, full_name: str, org_name: str | None = None
    ) -> tuple[User, str, str]:
        existing = await self.user_repo.get_by_email(email)
        if existing:
            raise ValidationError("Email already registered")

        org = None
        if org_name:
            slug = org_name.lower().replace(" ", "-")[:50]
            org = Organization(name=org_name, slug=f"{slug}-{uuid.uuid4().hex[:6]}")
            await self.org_repo.create(org)

        user = User(
            email=email,
            hashed_password=get_password_hash(password),
            full_name=full_name,
            role=UserRole.ADMIN if org else UserRole.MEMBER,
            organization_id=org.id if org else None,
        )
        await self.user_repo.create(user)

        access = create_access_token(str(user.id), extra_claims={"role": user.role.value})
        refresh = create_refresh_token(str(user.id))
        return user, access, refresh

    async def login(self, email: str, password: str) -> tuple[User, str, str]:
        user = await self.user_repo.get_by_email(email)
        if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")

        user.last_login = datetime.now(UTC)
        await self.user_repo.update(user)

        access = create_access_token(str(user.id), extra_claims={"role": user.role.value})
        refresh = create_refresh_token(str(user.id))
        return user, access, refresh


class WorkflowService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = WorkflowRepository(db)
        self.execution_repo = ExecutionRepository(db)
        self.db = db

    async def create(
        self,
        name: str,
        definition: dict,
        organization_id: uuid.UUID,
        created_by: uuid.UUID,
        **kwargs,
    ) -> Workflow:
        workflow = Workflow(
            name=name,
            definition=definition,
            organization_id=organization_id,
            created_by=created_by,
            description=kwargs.get("description"),
            trigger_type=kwargs.get("trigger_type", "manual"),
            trigger_config=kwargs.get("trigger_config"),
            tags=kwargs.get("tags"),
        )
        return await self.repo.create(workflow)

    async def get(self, workflow_id: uuid.UUID) -> Workflow:
        workflow = await self.repo.get_by_id(workflow_id)
        if not workflow:
            raise NotFoundError("Workflow not found")
        return workflow

    async def list_by_org(
        self, organization_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[Workflow]:
        return await self.repo.get_by_organization(organization_id, skip, limit)

    async def update(self, workflow_id: uuid.UUID, **updates) -> Workflow:
        workflow = await self.get(workflow_id)
        for key, value in updates.items():
            if value is not None and hasattr(workflow, key):
                setattr(workflow, key, value)
        workflow.version += 1
        return await self.repo.update(workflow)

    async def start_execution(
        self, workflow_id: uuid.UUID, user_id: uuid.UUID, input_data: dict | None = None
    ) -> Execution:
        workflow = await self.get(workflow_id)
        execution = Execution(
            workflow_id=workflow.id,
            user_id=user_id,
            input_data=input_data or {},
            status=ExecutionStatus.PENDING,
        )
        return await self.execution_repo.create(execution)


class KnowledgeService:
    def __init__(self, db: AsyncSession) -> None:
        self.kb_repo = KnowledgeBaseRepository(db)
        self.doc_repo = DocumentRepository(db)
        self.db = db
        self.settings = get_settings()

    async def create_knowledge_base(
        self,
        name: str,
        organization_id: uuid.UUID,
        created_by: uuid.UUID,
        **kwargs,
    ) -> KnowledgeBase:
        collection_name = f"kb_{uuid.uuid4().hex[:12]}"
        kb = KnowledgeBase(
            name=name,
            collection_name=collection_name,
            organization_id=organization_id,
            created_by=created_by,
            description=kwargs.get("description"),
            tags=kwargs.get("tags"),
            settings=kwargs.get("settings"),
        )
        return await self.kb_repo.create(kb)

    async def upload_document(
        self,
        kb_id: uuid.UUID,
        filename: str,
        content: bytes,
        uploaded_by: uuid.UUID,
    ) -> Document:
        kb = await self.kb_repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("Knowledge base not found")

        upload_dir = Path(self.settings.upload_dir) / str(kb_id)
        upload_dir.mkdir(parents=True, exist_ok=True)

        ext = Path(filename).suffix.lower()
        stored_name = f"{uuid.uuid4().hex}{ext}"
        file_path = upload_dir / stored_name

        with open(file_path, "wb") as f:
            f.write(content)

        doc = Document(
            knowledge_base_id=kb_id,
            filename=stored_name,
            original_filename=filename,
            file_type=ext.lstrip("."),
            file_size=len(content),
            file_path=str(file_path),
            uploaded_by=uploaded_by,
            status=DocumentStatus.PENDING,
        )
        return await self.doc_repo.create(doc)


class AnalyticsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.workflow_repo = WorkflowRepository(db)
        self.execution_repo = ExecutionRepository(db)

    async def get_overview(self, organization_id: uuid.UUID) -> dict:
        from sqlalchemy import func, select

        from models.workflow import Execution

        total_exec = await self.db.execute(
            select(func.count()).select_from(Execution)
            .join(Workflow)
            .where(Workflow.organization_id == organization_id)
        )
        total = total_exec.scalar_one()

        success_exec = await self.db.execute(
            select(func.count()).select_from(Execution)
            .join(Workflow)
            .where(
                Workflow.organization_id == organization_id,
                Execution.status == ExecutionStatus.COMPLETED,
            )
        )
        successful = success_exec.scalar_one()

        tokens_result = await self.db.execute(
            select(func.coalesce(func.sum(Execution.tokens_used), 0))
            .select_from(Execution)
            .join(Workflow)
            .where(Workflow.organization_id == organization_id)
        )
        total_tokens = tokens_result.scalar_one()

        cost_result = await self.db.execute(
            select(func.coalesce(func.sum(Execution.cost_usd), 0))
            .select_from(Execution)
            .join(Workflow)
            .where(Workflow.organization_id == organization_id)
        )
        total_cost = float(cost_result.scalar_one())

        latency_result = await self.db.execute(
            select(func.avg(Execution.duration_ms))
            .select_from(Execution)
            .join(Workflow)
            .where(
                Workflow.organization_id == organization_id,
                Execution.duration_ms.isnot(None),
            )
        )
        avg_latency = float(latency_result.scalar_one() or 0)

        active_workflows = await self.workflow_repo.count_active(organization_id)

        from models.knowledge import KnowledgeBase

        docs_result = await self.db.execute(
            select(func.coalesce(func.sum(KnowledgeBase.document_count), 0))
            .where(KnowledgeBase.organization_id == organization_id)
        )
        docs_indexed = docs_result.scalar_one()

        return {
            "total_executions": total,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "avg_latency_ms": avg_latency,
            "active_workflows": active_workflows,
            "documents_indexed": docs_indexed,
        }
