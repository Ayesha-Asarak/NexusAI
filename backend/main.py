"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from api import agents, analytics, auth, knowledge, websocket, workflows
from core.config import get_settings
from core.exceptions import NexusAIError
from core.logging import setup_logging
from database.mongodb import close_mongodb
from database.postgres import init_db
from database.qdrant import close_qdrant
from database.redis import close_redis
from middleware.error_handler import (
    RateLimitMiddleware,
    RequestLoggingMiddleware,
    nexusai_exception_handler,
)
from schemas import HealthResponse

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await init_db()
    yield
    await close_redis()
    await close_qdrant()
    await close_mongodb()


app = FastAPI(
    title="NexusAI Enterprise Agent Platform",
    description="Enterprise-grade multi-agent AI platform for business automation",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

app.add_exception_handler(NexusAIError, nexusai_exception_handler)

api_prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=api_prefix)
app.include_router(workflows.router, prefix=api_prefix)
app.include_router(knowledge.router, prefix=api_prefix)
app.include_router(agents.router, prefix=api_prefix)
app.include_router(analytics.router, prefix=api_prefix)
app.include_router(analytics.admin_router, prefix=api_prefix)
app.include_router(websocket.router, prefix=api_prefix)

if settings.prometheus_enabled:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    services = {"api": "healthy"}

    try:
        from database.redis import get_redis
        redis = await get_redis()
        await redis.ping()
        services["redis"] = "healthy"
    except Exception:
        services["redis"] = "unhealthy"

    try:
        from database.qdrant import get_qdrant
        qdrant = await get_qdrant()
        await qdrant.get_collections()
        services["qdrant"] = "healthy"
    except Exception:
        services["qdrant"] = "unhealthy"

    status = "healthy" if all(v == "healthy" for v in services.values()) else "degraded"
    return HealthResponse(status=status, version="1.0.0", services=services)


@app.get("/")
async def root():
    return {
        "name": "NexusAI Enterprise Agent Platform",
        "version": "1.0.0",
        "docs": "/docs",
    }
