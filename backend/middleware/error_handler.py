"""Global exception handlers and middleware."""

import time
from collections.abc import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    NexusAIError,
    NotFoundError,
    ValidationError,
)
from core.logging import get_logger
from database.redis import get_redis

logger = get_logger(__name__)


async def nexusai_exception_handler(request: Request, exc: NexusAIError) -> JSONResponse:
    status_map = {
        NotFoundError: 404,
        AuthenticationError: 401,
        AuthorizationError: 403,
        ValidationError: 422,
    }
    status_code = status_map.get(type(exc), 500)
    return JSONResponse(
        status_code=status_code,
        content={"error": exc.message, "details": exc.details},
    )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.monotonic()
        response = await call_next(request)
        duration = int((time.monotonic() - start) * 1000)

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration,
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        from core.config import get_settings

        settings = get_settings()
        client_ip = request.client.host if request.client else "unknown"
        key = f"rate_limit:{client_ip}"

        try:
            redis = await get_redis()
            current = await redis.incr(key)
            if current == 1:
                await redis.expire(key, settings.rate_limit_window_seconds)
            if current > settings.rate_limit_requests:
                return JSONResponse(
                    status_code=429,
                    content={"error": "Rate limit exceeded"},
                )
        except Exception:
            pass

        return await call_next(request)
