import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from yookassa import Configuration, Payment as YooPayment

from app.config import settings
from app.db.models import Payment, Subscription, User

logger = logging.getLogger(__name__)

# Настраиваем ЮKassa при импорте
Configuration.account_id = settings.yookassa_shop_id
Configuration.secret_key = settings.yookassa_secret_key


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def create_payment(db: AsyncSession, user: User) -> dict:
    """Создаёт платёж в ЮKassa, возвращает confirmation_url и payment_id."""
    idempotence_key = str(uuid.uuid4())
    payment = YooPayment.create(
        {
            "amount": {"value": f"{settings.pro_price_rub}.00", "currency": "RUB"},
            "confirmation": {
                "type": "redirect",
                "return_url": settings.yookassa_return_url,
            },
            "capture": True,
            "description": f"Pair Album Pro — {user.username}",
            "metadata": {"user_id": str(user.id)},
            "save_payment_method": True,  # сохраняем для будущих автоплатежей
        },
        idempotence_key,
    )

    # Сохраняем платёж в БД (pending)
    db_payment = Payment(
        user_id=user.id,
        yookassa_payment_id=payment.id,
        amount=float(payment.amount.value),
        currency=payment.amount.currency,
        status="pending",
        is_recurring=False,
    )
    db.add(db_payment)
    await db.commit()

    return {
        "payment_id": payment.id,
        "confirmation_url": payment.confirmation.confirmation_url,
    }


async def handle_webhook(db: AsyncSession, event: dict) -> None:
    """Обрабатывает вебхук от ЮKassa. Идемпотентно."""
    event_type = event.get("event")
    obj = event.get("object", {})
    payment_id = obj.get("id")
    if not payment_id:
        logger.warning("Webhook without payment id: %s", event)
        return

    # Ищем платёж в БД
    result = await db.execute(select(Payment).where(Payment.yookassa_payment_id == payment_id))
    db_payment = result.scalar_one_or_none()
    if not db_payment:
        logger.warning("Webhook for unknown payment: %s", payment_id)
        return

    # Идемпотентность: если уже обработан — выходим
    if db_payment.status == "succeeded" and event_type == "payment.succeeded":
        logger.info("Payment %s already processed", payment_id)
        return

    if event_type == "payment.succeeded":
        db_payment.status = "succeeded"
        user_id = uuid.UUID(obj["metadata"]["user_id"])
        method_id = obj.get("payment_method", {}).get("id")

        # Активируем / продлеваем подписку
        result = await db.execute(select(Subscription).where(Subscription.user_id == user_id))
        sub = result.scalar_one_or_none()

        now = _utcnow()
        if sub and sub.status == "active" and sub.current_period_end > now:
            # Продление: добавляем месяц к текущей дате окончания
            sub.current_period_end = sub.current_period_end + timedelta(days=30)
        else:
            # Новая подписка
            if not sub:
                sub = Subscription(user_id=user_id, plan="pro", status="active",
                                   current_period_start=now, current_period_end=now + timedelta(days=30))
                db.add(sub)
            else:
                sub.status = "active"
                sub.current_period_start = now
                sub.current_period_end = now + timedelta(days=30)

        if method_id:
            sub.yookassa_payment_method_id = method_id

        # Обновляем users.plan
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.plan = "pro"

    elif event_type == "payment.canceled":
        db_payment.status = "canceled"

    await db.commit()
    logger.info("Webhook processed: %s for payment %s", event_type, payment_id)


async def get_subscription_status(db: AsyncSession, user: User) -> dict:
    """Возвращает текущий статус подписки пользователя."""
    result = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
    sub = result.scalar_one_or_none()
    if not sub:
        return {"plan": user.plan, "status": "none", "current_period_end": None}
    return {
        "plan": sub.plan,
        "status": sub.status,
        "current_period_end": sub.current_period_end.isoformat(),
    }


async def cancel_subscription(db: AsyncSession, user: User) -> bool:
    """Отменяет подписку. Работает до конца оплаченного периода."""
    result = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
    sub = result.scalar_one_or_none()
    if not sub or sub.status != "active":
        return False
    sub.status = "canceled"
    await db.commit()
    return True
