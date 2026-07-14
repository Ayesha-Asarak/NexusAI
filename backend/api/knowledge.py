"""Knowledge base API routes."""

from uuid import UUID

from fastapi import APIRouter, File, Query, UploadFile

from core.config import get_settings
from core.dependencies import CurrentUser, DbSession
from schemas import (
    DocumentResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    PaginatedResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from services.business_services import KnowledgeService
from tasks.workflow_tasks import process_document_task

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


@router.post("/bases", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    data: KnowledgeBaseCreate, current_user: CurrentUser, db: DbSession
) -> KnowledgeBaseResponse:
    service = KnowledgeService(db)
    kb = await service.create_knowledge_base(
        name=data.name,
        organization_id=current_user.organization_id,
        created_by=current_user.id,
        description=data.description,
        tags=data.tags,
        settings=data.settings,
    )
    return KnowledgeBaseResponse.model_validate(kb)


@router.get("/bases", response_model=PaginatedResponse)
async def list_knowledge_bases(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    from repositories.knowledge_repository import KnowledgeBaseRepository

    repo = KnowledgeBaseRepository(db)
    skip = (page - 1) * page_size
    bases = await repo.get_by_organization(current_user.organization_id, skip, page_size)
    total = await repo.count()
    return PaginatedResponse(
        items=[KnowledgeBaseResponse.model_validate(kb) for kb in bases],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("/bases/{kb_id}/documents", response_model=DocumentResponse)
async def upload_document(
    kb_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
    file: UploadFile = File(...),
) -> DocumentResponse:
    settings = get_settings()
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        from core.exceptions import ValidationError
        raise ValidationError(f"File exceeds {settings.max_upload_size_mb}MB limit")

    service = KnowledgeService(db)
    doc = await service.upload_document(
        kb_id=kb_id,
        filename=file.filename or "unnamed",
        content=content,
        uploaded_by=current_user.id,
    )
    process_document_task.delay(str(doc.id), str(kb_id))
    return DocumentResponse.model_validate(doc)


@router.get("/bases/{kb_id}/documents", response_model=PaginatedResponse)
async def list_documents(
    kb_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaginatedResponse:
    from repositories.knowledge_repository import DocumentRepository

    repo = DocumentRepository(db)
    skip = (page - 1) * page_size
    docs = await repo.get_by_knowledge_base(kb_id, skip, page_size)
    return PaginatedResponse(
        items=[DocumentResponse.model_validate(d) for d in docs],
        total=len(docs),
        page=page,
        page_size=page_size,
        pages=1,
    )


@router.post("/query", response_model=RAGQueryResponse)
async def query_knowledge(
    data: RAGQueryRequest, current_user: CurrentUser, db: DbSession
) -> RAGQueryResponse:
    from rag.engine import RAGEngine

    engine = RAGEngine(db)
    result = await engine.query(
        query=data.query,
        knowledge_base_id=data.knowledge_base_id,
        top_k=data.top_k,
        use_reranking=data.use_reranking,
    )
    return RAGQueryResponse(
        answer=result["answer"],
        sources=result["sources"],
        tokens_used=result["tokens_used"],
    )
