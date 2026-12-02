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
    db_sub = get_subscription(db, subscription_id, user_id)
    if not db_sub:
        return None
    db.delete(db_sub)
    db.commit()
    return db_sub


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
