"""Authentication API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.dependencies import CurrentUser, DbSession
from schemas import TokenResponse, UserCreate, UserLogin, UserResponse
from services.business_services import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse)
async def register(data: UserCreate, db: DbSession) -> TokenResponse:
    service = AuthService(db)
    user, access, refresh = await service.register(
        email=data.email,
        password=data.password,
        full_name=data.full_name,
        org_name=data.full_name.split()[0] + "'s Organization",
    )
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: DbSession) -> TokenResponse:
    service = AuthService(db)
    _, access, refresh = await service.login(data.email, data.password)
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)
