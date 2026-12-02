"""ИИ-агент (Яндекс Алиса / YandexGPT) с локальным фоллбэком.

Если заданы YANDEX_CLOUD_API_KEY и YANDEX_FOLDER_ID — запросы уходят в
YandexGPT. Иначе используется встроенный разбор'intention, чтобы приложение
работало «из коробки» без облачных ключей.
"""
import os
import re
from datetime import datetime, timedelta
from typing import Optional, Tuple

import requests

from . import crud, models
from .schemas import AIRequest, AIResponse, SubscriptionCreate

YANDEX_API_KEY = os.getenv("YANDEX_CLOUD_API_KEY", "")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID", "")
YANDEXGPT_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"


def _call_yandex_gpt(system_prompt: str, user_text: str) -> Optional[str]:
    if not YANDEX_API_KEY or not YANDEX_FOLDER_ID:
        return None
    try:
        payload = {
            "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
            "completionOptions": {
                "stream": False,
                "temperature": 0.3,
                "maxTokens": 500,
            },
            "messages": [
                {"role": "system", "text": system_prompt},
                {"role": "user", "text": user_text},
            ],
        }
        headers = {
            "Authorization": f"Api-Key {YANDEX_API_KEY}",
            "Content-Type": "application/json",
        }
        resp = requests.post(YANDEXGPT_URL, json=payload, headers=headers, timeout=20)
        if resp.ok:
            data = resp.json()
            return data["result"]["alternatives"][0]["message"]["text"]
    except Exception:
        pass
    return None


_MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6,
    "июля": 7, "августа": 8, "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}


def _extract_cost(text: str) -> Optional[float]:
    m = re.search(r"(\d+[\.,]?\d*)\s*(руб|рублей|рубля|₽|rur|rub)", text, re.IGNORECASE)
    if m:
        return float(m.group(1).replace(",", "."))
    m = re.search(r"(\d+[\.,]?\d*)", text)
    return float(m.group(1).replace(",", ".")) if m else None


def _extract_cycle(text: str) -> str:
    if "год" in text or "году" in text or "year" in text.lower():
        return "yearly"
    return "monthly"


def _extract_name(text: str) -> str:
    m = re.search(r"(?:подписку|подписку\s+\"|на\s+\")?([^,.!?]{2,60})", text, re.IGNORECASE)
    candidate = m.group(1).strip() if m else ""
    candidate = re.sub(r"(добавь|добавить|создать|создай|отмени|удали|измени|редактиру)", "", candidate, flags=re.IGNORECASE).strip()
    return candidate or "Подписка"


def _parse_date(text: str) -> Optional[datetime]:
    today = datetime.utcnow()
    text_lower = text.lower()
    if "сегодня" in text_lower:
        return today
    if "завтра" in text_lower:
        return today + timedelta(days=1)
    m = re.search(r"(\d{1,2})\.\s*(\d{1,2})\.?\s*(\d{4})?", text_lower)
    if m:
        day = int(m.group(1))
        month = int(m.group(2))
        year = int(m.group(3)) if m.group(3) else today.year
        try:
            return datetime(year, month, day)
        except ValueError:
            pass
    m = re.search(r"(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)", text_lower)
    if m:
        day = int(m.group(1))
        month = _MONTHS[m.group(2)]
        year = today.year
        try:
            dt = datetime(year, month, day)
            if dt < today:
                dt = dt.replace(year=year + 1)
            return dt
        except ValueError:
            pass
    return None


def _classify_intent(text: str) -> Tuple[str, dict]:
    text_lower = text.lower()
    data: dict = {}

    analytics_keywords = [
        "сколько", "трат", "аналитик", "потратил", "расход", "на что", "пустую",
        "рациональн", "экономи", "отчет", "статистик",
    ]
    if any(k in text_lower for k in analytics_keywords):
        return "analytics", data

    delete_keywords = ["удали", "отмени", "убери", "прекрати", "отпиши"]
    if any(k in text_lower for k in delete_keywords):
        return "delete", data

    edit_keywords = ["измени", "редактируй", "переимен", "измени стоимость", "перенес"]
    if any(k in text_lower for k in edit_keywords):
        return "edit", data

    add_keywords = ["добав", "созда", "оформи", "заведи"]
    if any(k in text_lower for k in add_keywords):
        data["name"] = _extract_name(text)
        data["service_name"] = data["name"]
        cost = _extract_cost(text)
        if cost is not None:
            data["cost"] = cost
        data["billing_cycle"] = _extract_cycle(text)
        data["start_date"] = _parse_date(text) or datetime.utcnow()
        data["status"] = "active"
        data["category"] = "Прочее"
        return "add", data

    return "unknown", data


def _local_ai_reply(user_id: int, message: str, db) -> AIResponse:
    intent, data = _classify_intent(message)

    if intent == "add":
        try:
            sub_in = SubscriptionCreate(
                name=data.get("name", "Подписка"),
                service_name=data.get("service_name", "Подписка"),
                cost=float(data.get("cost", 0)),
                currency="RUB",
                billing_cycle=data.get("billing_cycle", "monthly"),
                start_date=data.get("start_date", datetime.utcnow()),
                end_date=None,
                status="active",
                category=data.get("category", "Прочее"),
            )
            sub = crud.create_subscription(db, sub_in, user_id)
            return AIResponse(
                reply=(
                    f"Готово! Добавил подписку «{sub.name}» на сумму "
                    f"{sub.cost} {sub.currency} ({sub.billing_cycle})."
                ),
                action="add",
                action_data={"subscription_id": sub.id},
            )
        except Exception as exc:
            return AIResponse(reply=f"Не удалось добавить подписку: {exc}")

    if intent == "delete":
        subs = crud.get_all_user_subscriptions(db, user_id)
        active = [s for s in subs if s.status == "active"]
        if not active:
            return AIResponse(reply="У вас нет активных подписок для удаления.")
        target = active[0]
        crud.set_subscription_status(db, target.id, user_id, "deleted")
        return AIResponse(
            reply=f"Подписку «{target.name}» пометил как удалённую.",
            action="delete",
            action_data={"subscription_id": target.id},
        )

    if intent == "edit":
        return AIResponse(
            reply="Что именно вы хотите изменить? Назовите подписку и новые параметры."
        )

    if intent == "analytics":
        subs = crud.get_all_user_subscriptions(db, user_id)
        active = [s for s in subs if s.status == "active"]
        total = sum(s.cost for s in active)
        if not active:
            return AIResponse(reply="Активных подписок пока нет, расходов нет.")
        names = ", ".join(s.name for s in active[:5])
        return AIResponse(
            reply=(
                f"Всего на активные подписки тратите {total} {active[0].currency} "
                f"(цикл: {active[0].billing_cycle}).\n"
                f"Подписки: {names}.\n"
                f"Чтобы сэкономить, посмотрите подписки, которыми редко пользуетесь."
            ),
            action="analytics",
            action_data={"total": total},
        )

    return AIResponse(
        reply=(
            "Я умею только управлять подписками: добавлять, редактировать, "
            "удалять и давать аналитику по расходам. Скажите, например: "
            "\"добавь подписку Кинопоиск 299 рублей в месяц\"."
        )
    )


def process_ai_message(user_id: int, message: str, db) -> AIResponse:
    """Главная точка входа ИИ-агента."""
    gpt_reply = _call_yandex_gpt(
        system_prompt=(
            "Ты — помощник приложения SubTrack (трекер подписок). "
            "Ты можешь только: добавлять подписки, редактировать их, удалять, "
            "давать аналитику по расходам. Не пиши код, не отвечай на посторонние вопросы. "
            "Отвечай по-русски, кратко и по существу."
        ),
        user_text=message,
    )
    if gpt_reply:
        return AIResponse(reply=gpt_reply)
    return _local_ai_reply(user_id, message, db)


def alice_webhook_handler(payload: dict, db) -> dict:
    """Формат ответа, совместимый с Яндекс Диалогами (Алиса)."""
    request = payload.get("request", {})
    session = payload.get("session", {})
    user_id = session.get("user_id", "anonymous")
    utterance = request.get("command", "") or request.get("original_utterance", "")

    response = {
        "response": {
            "text": "Привет! Я aiutант SubTrack. Авторизуйтесь в приложении, чтобы я управлял вашими подписками.",
            "end_session": False,
        },
        "session": session,
        "version": payload.get("version", "1.0"),
    }
    return response

