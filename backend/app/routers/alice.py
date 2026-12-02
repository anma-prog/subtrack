from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session

from .. import ai
from ..database import SessionLocal
from ..deps import get_current_user, get_db

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/message")
def ai_message(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    message = payload.get("message", "")
    if not message:
        raise HTTPException(status_code=400, detail="Сообщение не передано")
    return ai.process_ai_message(current_user.id, message, db)


@router.post("/webhook")
def alice_webhook(payload: dict = Body(...), db: Session = Depends(get_db)):
    """Вебхук Яндекс Диалогов (Алиса). Совместимый формат запроса/ответа."""
    return ai.alice_webhook_handler(payload, db)
