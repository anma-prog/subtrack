from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import ai, schemas
from ..deps import get_current_user, get_db

router = APIRouter()


@router.get("/history")
def ai_history(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return {"messages": ai.get_history(current_user.id, db)}


@router.post("/message", response_model=schemas.AIResponse)
def ai_message(
    payload: schemas.AIRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Сообщение не передано")
    client_history = (
        [{"role": turn.role, "text": turn.text} for turn in payload.history]
        if payload.history
        else None
    )
    return ai.process_ai_message(current_user.id, message, db, client_history)


@router.post("/webhook")
def alice_webhook(payload: dict = Body(...), db: Session = Depends(get_db)):
    """Вебхук Яндекс Диалогов (Алиса). Совместимый формат запроса/ответа."""
    return ai.alice_webhook_handler(payload, db)
