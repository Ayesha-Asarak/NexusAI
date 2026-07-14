"""Agent API routes."""

from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import select

from agents.graph import AgentOrchestrator
from core.dependencies import CurrentUser, DbSession
from models.agent import AgentConfig
from schemas import AgentConfigCreate, AgentConfigResponse, AgentTaskRequest, AgentTaskResponse, PaginatedResponse

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.post("/execute", response_model=AgentTaskResponse)
async def execute_agent_task(
    data: AgentTaskRequest, current_user: CurrentUser, db: DbSession
) -> AgentTaskResponse:
    knowledge_context = ""
    if data.knowledge_base_ids:
        from rag.engine import RAGEngine

        rag = RAGEngine(db)
        for kb_id in data.knowledge_base_ids:
            result = await rag.query(data.task, kb_id, top_k=3)
            knowledge_context += result.get("answer", "") + "\n"

    orchestrator = AgentOrchestrator()
    result = await orchestrator.execute_task(
        task=data.task,
        context=data.context,
        knowledge_context=knowledge_context,
    )

    return AgentTaskResponse(
        result=result["result"],
        agents_used=result["agents_used"],
        trace=result["trace"],
        tokens_used=result["tokens_used"],
        cost_usd=0.0,
    )


@router.post("/configs", response_model=AgentConfigResponse)
async def create_agent_config(
    data: AgentConfigCreate, current_user: CurrentUser, db: DbSession
) -> AgentConfigResponse:
    from models.agent import AgentType

    config = AgentConfig(
        name=data.name,
        agent_type=AgentType(data.agent_type),
        description=data.description,
        system_prompt=data.system_prompt,
        llm_provider=data.llm_provider,
        llm_model=data.llm_model,
        temperature=data.temperature,
        max_tokens=data.max_tokens,
        tools=data.tools,
        config=data.config,
        organization_id=current_user.organization_id,
        created_by=current_user.id,
    )
    db.add(config)
    await db.flush()
    await db.refresh(config)
    return AgentConfigResponse.model_validate(config)


@router.get("/configs", response_model=PaginatedResponse)
async def list_agent_configs(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    skip = (page - 1) * page_size
    result = await db.execute(
        select(AgentConfig)
        .where(
            (AgentConfig.organization_id == current_user.organization_id)
            | (AgentConfig.is_public == True)  # noqa: E712
        )
        .offset(skip)
        .limit(page_size)
    )
    configs = list(result.scalars().all())
    return PaginatedResponse(
        items=[AgentConfigResponse.model_validate(c) for c in configs],
        total=len(configs),
        page=page,
        page_size=page_size,
        pages=1,
    )


@router.get("/marketplace", response_model=PaginatedResponse)
async def agent_marketplace(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    skip = (page - 1) * page_size
    result = await db.execute(
        select(AgentConfig)
        .where(AgentConfig.is_public == True)  # noqa: E712
        .offset(skip)
        .limit(page_size)
    )
    configs = list(result.scalars().all())
    return PaginatedResponse(
        items=[AgentConfigResponse.model_validate(c) for c in configs],
        total=len(configs),
        page=page,
        page_size=page_size,
        pages=1,
    )
