from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import User
from app.db.session import get_db
from app.services import payment_service

router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/subscribe")
async def subscribe(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if user.plan == "pro":
        raise HTTPException(400, "У вас уже активна подписка Pro")
    try:
        result = await payment_service.create_payment(db, user)
    except Exception as e:
        raise HTTPException(500, f"Ошибка ЮKassa: {str(e)}")
    return result


@router.post("/webhook/yookassa")
async def yookassa_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Вебхук от ЮKassa. Не требует авторизации."""
    event = await request.json()
    await payment_service.handle_webhook(db, event)
    return {"status": "ok"}


@router.get("/status")
async def status(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await payment_service.get_subscription_status(db, user)


@router.post("/cancel")
async def cancel(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    ok = await payment_service.cancel_subscription(db, user)
    if not ok:
        raise HTTPException(400, "Нет активной подписки")
    return {"status": "canceled"}
