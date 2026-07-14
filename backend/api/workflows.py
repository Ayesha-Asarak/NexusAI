"""Workflow API routes."""

from uuid import UUID

from fastapi import APIRouter, Query

from core.dependencies import CurrentUser, DbSession
from schemas import (
    ExecutionCreate,
    ExecutionResponse,
    PaginatedResponse,
    WorkflowCreate,
    WorkflowResponse,
    WorkflowUpdate,
)
from services.business_services import WorkflowService
from tasks.workflow_tasks import execute_workflow_task

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.post("", response_model=WorkflowResponse)
async def create_workflow(
    data: WorkflowCreate, current_user: CurrentUser, db: DbSession
) -> WorkflowResponse:
    if not current_user.organization_id:
        from core.exceptions import ValidationError
        raise ValidationError("User must belong to an organization")

    service = WorkflowService(db)
    workflow = await service.create(
        name=data.name,
        definition=data.definition.model_dump(),
        organization_id=current_user.organization_id,
        created_by=current_user.id,
        description=data.description,
        trigger_type=data.trigger_type,
        trigger_config=data.trigger_config,
        tags=data.tags,
    )
    return WorkflowResponse.model_validate(workflow)


@router.get("", response_model=PaginatedResponse)
async def list_workflows(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    service = WorkflowService(db)
    skip = (page - 1) * page_size
    workflows = await service.list_by_org(current_user.organization_id, skip, page_size)
    total = await service.repo.count_by_organization(current_user.organization_id)
    return PaginatedResponse(
        items=[WorkflowResponse.model_validate(w) for w in workflows],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: UUID, current_user: CurrentUser, db: DbSession
) -> WorkflowResponse:
    service = WorkflowService(db)
    workflow = await service.get(workflow_id)
    return WorkflowResponse.model_validate(workflow)


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: UUID,
    data: WorkflowUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> WorkflowResponse:
    service = WorkflowService(db)
    updates = data.model_dump(exclude_unset=True)
    if "definition" in updates and updates["definition"]:
        updates["definition"] = updates["definition"]
    workflow = await service.update(workflow_id, **updates)
    return WorkflowResponse.model_validate(workflow)


@router.post("/executions", response_model=ExecutionResponse)
async def start_execution(
    data: ExecutionCreate, current_user: CurrentUser, db: DbSession
) -> ExecutionResponse:
    service = WorkflowService(db)
    execution = await service.start_execution(
        data.workflow_id, current_user.id, data.input_data
    )
    execute_workflow_task.delay(str(execution.id))
    return ExecutionResponse.model_validate(execution)


@router.get("/executions/list", response_model=PaginatedResponse)
async def list_executions(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    from repositories.workflow_repository import ExecutionRepository

    repo = ExecutionRepository(db)
    skip = (page - 1) * page_size
    executions = await repo.get_by_user(current_user.id, skip, page_size)
    total = await repo.count()
    return PaginatedResponse(
        items=[ExecutionResponse.model_validate(e) for e in executions],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )
