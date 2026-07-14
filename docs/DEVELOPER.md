# Developer Guide

## Architecture Principles

- **Clean Architecture**: API → Services → Repositories → Models
- **Dependency Injection**: FastAPI `Depends()` for auth, DB sessions
- **CQRS Pattern**: Separate read/write paths in repositories
- **SOLID**: Single-responsibility agents, provider abstraction for LLMs

## Adding a New Agent

1. Add enum value in `backend/models/agent.py` → `AgentType`
2. Add prompt in `backend/agents/prompts.py`
3. Create node function in `backend/agents/nodes.py`
4. Register in `backend/agents/graph.py`
5. Add to frontend `AGENT_TYPES` in `WorkflowBuilder.tsx`

## Adding a New LLM Provider

1. Create provider class extending `BaseLLMProvider` in `services/llm_service.py`
2. Register in `LLMService.get_provider()` provider map
3. Add API key to `core/config.py` Settings
4. Update `.env.example`

## Adding a Workflow Node Type

1. Add handler in `workflows/engine.py` → `NODE_HANDLERS`
2. Implement `_execute_{type}_node` method
3. Add to frontend node palette in `WorkflowBuilder.tsx`

## Database Migrations

Tables are auto-created on startup via SQLAlchemy `create_all`.
For production, use Alembic:

```bash
cd backend
alembic init alembic
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Running Tests

```bash
cd backend
pytest tests/ -v --cov=. --cov-report=html
```

## Code Style

- Python: Ruff linter, type hints everywhere
- TypeScript: Strict mode, no `any`
- Comments only for non-obvious business logic

## Sequence: Multi-Agent Task Execution

```
User → POST /agents/execute
  → AgentOrchestrator.execute_task()
    → LangGraph: planner → supervisor → [agents...] → finish
      → Each agent: LLMService.complete()
      → Supervisor decides next agent
    → Return result + trace + tokens
  → Response to user
```

## Sequence: RAG Document Ingestion

```
Upload → POST /knowledge/bases/{id}/documents
  → Celery: process_document_task
    → DocumentExtractor.extract()
    → TextChunker.chunk()
    → LLMService.embed()
    → Qdrant upsert_vectors()
    → Update document status → indexed
```
