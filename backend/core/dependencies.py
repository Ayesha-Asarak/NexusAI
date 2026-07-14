"""FastAPI dependency injection container."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import AuthenticationError, AuthorizationError
from core.security import decode_token
from database.postgres import get_db_session
from models.user import User, UserRole
from repositories.user_repository import UserRepository


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    db: AsyncSession = Depends(get_db_session),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationError("Missing or invalid authorization header")

    token = authorization.removeprefix("Bearer ")
    payload = decode_token(token)

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid token payload")

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User not found or inactive")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        raise AuthenticationError("Inactive user")
    return current_user


def require_role(*roles: UserRole):
    async def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in roles and not current_user.is_superuser:
            raise AuthorizationError(f"Requires one of roles: {[r.value for r in roles]}")
        return current_user

    return role_checker


RequireAdmin = Depends(require_role(UserRole.ADMIN))
RequireMember = Depends(require_role(UserRole.ADMIN, UserRole.MEMBER, UserRole.VIEWER))

CurrentUser = Annotated[User, Depends(get_current_active_user)]
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
