from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from . import models, schemas


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def create_user(db: Session, user: schemas.UserCreate, hashed_password: str):
    db_user = models.User(
        email=user.email,
        hashed_password=hashed_password,
        is_active=True,
        created_at=datetime.utcnow(),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_or_create_user_by_alice_id(db: Session, alice_id: str):
    """Возвращает/создаёт пользователя по session.user_id из Яндекс Диалогов.

    Возвращает None, если alice_id пустой или 'anonymous' — такому
    пользователю нельзя доверять операции с подписками.
    """
    if not alice_id or alice_id == "anonymous":
        return None

    user = db.query(models.User).filter(models.User.alice_id == alice_id).first()
    if user is not None:
        return user

    user = models.User(
        email=f"alice_{alice_id}@local",
        hashed_password="",       # вход только через Алису
        is_active=True,
        alice_id=alice_id,
        created_at=datetime.utcnow(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_subscription(db: Session, subscription_id: int, user_id: int):
    return (
        db.query(models.Subscription)
        .filter(
            models.Subscription.id == subscription_id,
            models.Subscription.user_id == user_id,
        )
        .first()
    )


def get_subscriptions(
    db: Session,
    user_id: int,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
):
    query = db.query(models.Subscription).filter(models.Subscription.user_id == user_id)
    if status:
        query = query.filter(models.Subscription.status == status)
    return query.offset(skip).limit(limit).all()


def create_subscription(db: Session, sub: schemas.SubscriptionCreate, user_id: int):
    db_sub = models.Subscription(
        user_id=user_id,
        name=sub.name,
        service_name=sub.service_name,
        cost=sub.cost,
        currency=sub.currency,
        billing_cycle=sub.billing_cycle,
        start_date=sub.start_date,
        end_date=sub.end_date,
        status=sub.status,
        category=sub.category,
        created_at=datetime.utcnow(),
    )
    db.add(db_sub)
    db.commit()
    db.refresh(db_sub)
    return db_sub


def update_subscription(
    db: Session, subscription_id: int, user_id: int, sub: schemas.SubscriptionUpdate
):
    db_sub = get_subscription(db, subscription_id, user_id)
    if not db_sub:
        return None
    update_data = sub.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_sub, field, value)
    db_sub.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_sub)
    return db_sub


def delete_subscription(db: Session, subscription_id: int, user_id: int):
    """Мягкое удаление: устанавливает статус 'deleted' (запись остаётся в БД)."""
    db_sub = get_subscription(db, subscription_id, user_id)
    if not db_sub:
        return None
    db_sub.status = "deleted"
    db_sub.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_sub)
    return db_sub


def hard_delete_subscription(db: Session, subscription_id: int, user_id: int):
    """Физическое удаление записи из БД. Возвращает True если удалено, None если не найдено."""
    db_sub = get_subscription(db, subscription_id, user_id)
    if not db_sub:
        return None
    db.delete(db_sub)
    db.commit()
    return True


def set_subscription_status(
    db: Session, subscription_id: int, user_id: int, status: str
):
    db_sub = get_subscription(db, subscription_id, user_id)
    if not db_sub:
        return None
    db_sub.status = status
    db_sub.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_sub)
    return db_sub


def get_all_user_subscriptions(db: Session, user_id: int):
    return (
        db.query(models.Subscription)
        .filter(models.Subscription.user_id == user_id)
        .all()
    )


def get_subscription_by_name(db: Session, user_id: int, name: str):
    """Найти подписку пользователя по названию (частичное совпадение, регистронезависимо)."""
    return (
        db.query(models.Subscription)
        .filter(
            models.Subscription.user_id == user_id,
            models.Subscription.name.ilike(f"%{name}%"),
            models.Subscription.status != "deleted",
        )
        .first()
    )


def auto_expire_subscriptions(db: Session, user_id: int):
    """Переводит активные подписки с прошедшей end_date в статус 'expired'."""
    now = datetime.utcnow()
    subs = (
        db.query(models.Subscription)
        .filter(
            models.Subscription.user_id == user_id,
            models.Subscription.status == "active",
            models.Subscription.end_date.isnot(None),
            models.Subscription.end_date < now,
        )
        .all()
    )
    for s in subs:
        s.status = "expired"
        s.updated_at = now
    db.commit()
    return subs


def renew_subscription(db: Session, subscription_id: int, user_id: int):
    """Продлить подписку: статус -> active, start_date = сегодня, end_date = None."""
    sub = get_subscription(db, subscription_id, user_id)
    if not sub:
        return None
    sub.status = "active"
    sub.start_date = datetime.utcnow()
    sub.end_date = None
    sub.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(sub)
    return sub