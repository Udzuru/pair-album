from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.rate_limit import check_rate_limit
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import LoginPayload, RegisterPayload, TokenResponse
from app.schemas.user import UserMe
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=TokenResponse)
async def register(
    data: RegisterPayload, request: Request, db: AsyncSession = Depends(get_db)
):
    ip = _client_ip(request)
    if not check_rate_limit(f"reg:{ip}", limit=5, window_sec=300):
        raise HTTPException(429, "Слишком много попыток регистрации")
    user = await auth_service.register(db, data.username, data.password)
    if not user:
        raise HTTPException(409, "Имя занято или недопустимо (3-20: a-z, 0-9, _)")
    return TokenResponse(token=auth_service.issue_token(user), id=str(user.id), username=user.username)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginPayload, request: Request, db: AsyncSession = Depends(get_db)):
    ip = _client_ip(request)
    if not check_rate_limit(f"login:{ip}", limit=10, window_sec=60):
        raise HTTPException(429, "Слишком много попыток, подождите минуту")
    user = await auth_service.authenticate(db, data.username, data.password)
    if not user:
        raise HTTPException(401, "Неверное имя или пароль")
    return TokenResponse(token=auth_service.issue_token(user), id=str(user.id), username=user.username)


@router.get("/me", response_model=UserMe)
async def me(user: User = Depends(current_user)):
    return UserMe(id=str(user.id), username=user.username, plan=user.plan, is_admin=user.is_admin)
