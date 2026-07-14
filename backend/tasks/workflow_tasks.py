"""Background tasks for document processing and workflow execution."""

import asyncio
from uuid import UUID

from tasks.celery_app import celery_app


def run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="tasks.process_document", bind=True, max_retries=3)
def process_document_task(self, document_id: str, knowledge_base_id: str) -> dict:
    async def _process():
        from database.postgres import async_session_factory
        from models.knowledge import Document, KnowledgeBase
        from rag.engine import RAGEngine

        async with async_session_factory() as session:
            doc = await session.get(Document, UUID(document_id))
            kb = await session.get(KnowledgeBase, UUID(knowledge_base_id))
            if not doc or not kb:
                return {"status": "error", "message": "Document or KB not found"}

            engine = RAGEngine(session)
            chunk_count = await engine.ingest_document(doc, kb)
            await session.commit()
            return {"status": "success", "chunks": chunk_count}

    try:
        return run_async(_process())
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@celery_app.task(name="tasks.execute_workflow", bind=True, max_retries=1)
def execute_workflow_task(self, execution_id: str) -> dict:
    async def _execute():
        from database.postgres import async_session_factory
        from models.workflow import Execution, Workflow
        from workflows.engine import WorkflowEngine

        async with async_session_factory() as session:
            execution = await session.get(Execution, UUID(execution_id))
            if not execution:
                return {"status": "error", "message": "Execution not found"}

            workflow = await session.get(Workflow, execution.workflow_id)
            if not workflow:
                return {"status": "error", "message": "Workflow not found"}

            engine = WorkflowEngine(session)
            await engine.execute(execution, workflow)
            await session.commit()
            return {
                "status": execution.status.value,
                "duration_ms": execution.duration_ms,
            }

    try:
        return run_async(_execute())
    except Exception as exc:
        self.retry(exc=exc, countdown=30)
