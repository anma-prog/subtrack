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


@router.delete("/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    sub = crud.delete_subscription(db, subscription_id, current_user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return None


@router.patch("/{subscription_id}/status", response_model=schemas.SubscriptionRead)
def set_status(
    subscription_id: int,
    status_in: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    sub = crud.set_subscription_status(db, subscription_id, current_user.id, status_in)
    if not sub:
        raise HTTPException(status_code=404, detail="Подписка не найдена")
    return sub
