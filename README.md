# NexusAI Enterprise Agent Platform

An enterprise-grade multi-agent AI platform where autonomous AI agents collaborate to solve real business tasks. This is not a chatbot — it is an AI operating system for businesses.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                         │
│  Dashboard │ Workflow Builder │ Knowledge │ Agents │ Analytics  │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST / WebSocket
┌──────────────────────────▼──────────────────────────────────────┐
│                     FastAPI Backend                              │
│  Auth │ Workflows │ Agents │ Knowledge │ Analytics │ Admin       │
├─────────────────────────────────────────────────────────────────┤
│  LangGraph Multi-Agent System (14 Agents + Supervisor)          │
│  RAG Engine │ Workflow Engine │ Memory Manager │ LLM Service    │
└──────┬──────────┬──────────┬──────────┬─────────────────────────┘
       │          │          │          │
  PostgreSQL   Redis     Qdrant    MongoDB
       │          │
              Celery Workers
```

## Features

### Multi-Agent System (LangGraph)
- **Planner Agent** — Creates execution plans
- **Supervisor Agent** — Dynamically routes to specialized agents
- **Research, RAG, SQL, Data Analyst, Python, Web Search** agents
- **Email, Report, Documentation, QA, Security, Code Reviewer** agents

### RAG Engine
- Document ingestion: PDF, DOCX, CSV, Excel, PowerPoint, TXT, Markdown, Images (OCR)
- Intelligent chunking with overlap
- Hybrid search: semantic + keyword (BM25) + cross-encoder re-ranking
- Source citation and conversation memory

### LLM Provider Abstraction
- OpenAI, Anthropic, Gemini, DeepSeek, Groq, Mistral
- Streaming, function calling, structured output, JSON mode
- Token tracking and cost analytics

### Visual Workflow Builder
- Drag-and-drop React Flow interface
- Agent, LLM, Condition, Loop, Webhook, API, Human Approval, Database nodes
- Import/export workflows as JSON

### Enterprise Features
- JWT + OAuth authentication, RBAC
- Multi-tenancy with organizations
- Rate limiting, audit logs, encryption
- Prometheus metrics + Grafana dashboards
- Celery background task processing

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env with your API keys (OPENAI_API_KEY, etc.)
```

### 2. Start with Docker Compose

```bash
docker-compose up -d
```

Services:
| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |

### 3. Local Development

**Backend:**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Celery Worker:**
```bash
cd backend
celery -A tasks.celery_app worker --loglevel=info
```

## Project Structure

```
├── backend/
│   ├── api/              # FastAPI route handlers
│   ├── agents/           # LangGraph multi-agent system
│   ├── core/             # Config, security, dependencies
│   ├── database/         # PostgreSQL, Redis, Qdrant, MongoDB
│   ├── memory/           # Short/long-term, conversation, entity memory
│   ├── middleware/        # Error handling, rate limiting
│   ├── models/           # SQLAlchemy ORM models
│   ├── rag/              # RAG engine (extract, chunk, search)
│   ├── repositories/     # Data access layer
│   ├── schemas/          # Pydantic request/response schemas
│   ├── services/         # Business logic + LLM abstraction
│   ├── tasks/            # Celery background tasks
│   ├── workflows/        # Workflow execution engine
│   └── tests/            # Pytest test suite
├── frontend/
│   └── src/
│       ├── components/   # WorkflowBuilder, shared UI
│       ├── layouts/      # Dashboard layout with sidebar
│       ├── pages/        # All application pages
│       ├── services/     # API client
│       ├── store/        # Zustand state management
│       └── types/        # TypeScript interfaces
├── docker-compose.yml
├── nginx/                # Reverse proxy config
└── monitoring/           # Prometheus + Grafana
```

## API Endpoints

| Module | Endpoints |
|--------|-----------|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Workflows | CRUD + `POST /workflows/executions` |
| Knowledge | CRUD + document upload + `POST /knowledge/query` |
| Agents | `POST /agents/execute`, agent configs, marketplace |
| Analytics | Overview + daily metrics |
| Admin | Users, audit logs |
| WebSocket | `WS /ws/executions/{id}` |

## Testing

```bash
cd backend
pytest tests/ -v
```

## Deployment

### AWS / Azure / Railway / Render
1. Build Docker images from `backend/Dockerfile` and `frontend/Dockerfile`
2. Set environment variables from `.env.example`
3. Deploy PostgreSQL, Redis, Qdrant as managed services
4. Run backend, Celery worker, and frontend containers
5. Configure NGINX reverse proxy

## License

Proprietary — NexusAI Enterprise Agent Platform
