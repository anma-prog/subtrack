from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..deps import get_current_user, get_db

router = APIRouter()


@router.get("", response_model=list[schemas.SubscriptionRead])
def list_subscriptions(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Автоматически переводим истёкшие активные подписки в 'expired'
    crud.auto_expire_subscriptions(db, current_user.id)
    return crud.get_subscriptions(db, current_user.id, status=status)


@router.post("", response_model=schemas.SubscriptionRead, status_code=status.HTTP_201_CREATED)
def create_subscription(
    sub_in: schemas.SubscriptionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return crud.create_subscription(db, sub_in, current_user.id)


@router.get("/{subscription_id}", response_model=schemas.SubscriptionRead)
def get_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    sub = crud.get_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return sub


@router.patch("/{subscription_id}", response_model=schemas.SubscriptionRead)
def update_subscription(
    subscription_id: int,
    sub_in: schemas.SubscriptionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    sub = crud.update_subscription(db, subscription_id, current_user.id, sub_in)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return sub


@router.delete("/{subscription_id}", response_model=schemas.SubscriptionRead)
def delete_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Мягкое удаление: активная/истёчная подписка переходит в статус 'deleted'."""
    sub = crud.delete_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return sub


@router.patch("/{subscription_id}/restore", response_model=schemas.SubscriptionRead)
def restore_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Восстановить удалённую подписку (статус -> 'active')."""
    sub = crud.get_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    if sub.status != "deleted":
        raise HTTPException(status_code=400, detail="Можно восстановить только удалённую подписку")
    sub = crud.set_subscription_status(db, subscription_id, current_user.id, "active")
    return sub


@router.delete("/{subscription_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
def delete_subscription_permanent(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Физическое удаление только для уже удалённых подписок."""
    sub = crud.get_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    if sub.status != "deleted":
        raise HTTPException(status_code=400, detail="Можно полностью удалить только удалённую подписку")
    result = crud.hard_delete_subscription(db, subscription_id, current_user.id)
    if not result:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return None


@router.post("/{subscription_id}/renew", response_model=schemas.SubscriptionRead)
def renew_subscription_endpoint(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Продлить подписку: старая остаётся expired, создаётся новая active с сегодняшней датой."""
    sub = crud.renew_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return sub
