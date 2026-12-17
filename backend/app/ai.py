"""Диалоговый помощник подписок.

Память реплик и незаконченное действие хранятся у пользователя. Команда
добирает название, цену и период в следующих сообщениях. Похожие названия
находятся без точного совпадения. Если заданы ключи YandexGPT, болтовня
идёт в модель вместе с историей диалога; создание и удаление выполняет код.
"""
import json
import os
import re
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from typing import Optional

import requests

from . import crud
from .schemas import AIResponse, SubscriptionCreate, SubscriptionUpdate

YANDEX_API_KEY = os.getenv("YANDEX_CLOUD_API_KEY", "")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID", "")
YANDEXGPT_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

_HISTORY_LIMIT = 20

_MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6,
    "июля": 7, "августа": 8, "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}

_ALIAS_GROUPS = (
    {"кинопоиск", "kinopoisk", "кинопоискплюс", "кинопоискhd"},
    {"spotify", "спотифай", "спотифаи"},
    {"netflix", "нетфликс", "нетфликса"},
    {"youtube", "ютуб", "ютубпремиум", "ютьюб"},
    {"ivi", "иви"},
    {"yandex", "яндекс", "яндексплюс", "яндексмузыка", "яндексплюс"},
    {"apple", "эпл", "applemusic", "эплмьюзик"},
    {"okko", "окко"},
    {"premier", "премьер"},
    {"telegram", "телеграм", "телегрампремиум"},
    {"chatgpt", "чатгпт", "openai", "опенаи"},
    {"notion", "ноушн"},
    {"figma", "фигма"},
    {"vk", "вк", "вкмузыка"},
)

_PRONOUNS = {
    "ее", "её", "его", "эту", "этот", "эта", "это", "неё", "нее", "ним", "ней",
    "ту", "тот", "та", "них", "им", "ей",
}

_YES = {"да", "ага", "угу", "ок", "окей", "хорошо", "давай", "верно", "точно", "подтверждаю", "удаляй", "удали"}
_NO = {"нет", "не", "неа", "не надо", "отмена", "отмени", "стоп", "забудь", "отстань"}

_ORDINALS = {
    "первую": 1, "первый": 1, "первая": 1, "1": 1,
    "вторую": 2, "второй": 2, "вторая": 2, "2": 2,
    "третью": 3, "третий": 3, "третья": 3, "3": 3,
    "четвертую": 4, "четвёртую": 4, "четвертый": 4, "4": 4,
    "пятую": 5, "пятый": 5, "5": 5,
}


def _call_yandex_gpt(system_prompt: str, history: list) -> Optional[str]:
    if not YANDEX_API_KEY or not YANDEX_FOLDER_ID:
        return None
    messages = [{"role": "system", "text": system_prompt}]
    dialog = []
    for item in history[-12:]:
        text = (item.get("text") or "").strip()
        if not text:
            continue
        role = "assistant" if item.get("role") in ("assistant", "bot") else "user"
        if dialog and dialog[-1]["role"] == role:
            dialog[-1]["text"] += "\n" + text
        else:
            dialog.append({"role": role, "text": text})
    if dialog and dialog[0]["role"] != "user":
        dialog.insert(0, {"role": "user", "text": "Привет"})
    if not dialog:
        return None
    messages.extend(dialog)
    try:
        payload = {
            "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
            "completionOptions": {"stream": False, "temperature": 0.3, "maxTokens": 500},
            "messages": messages,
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
        return None
    return None


def _norm(value: str) -> str:
    text = (value or "").lower().replace("ё", "е")
    return re.sub(r"[^a-zа-я0-9]+", "", text)


def _status(sub) -> str:
    return sub.status.value if hasattr(sub.status, "value") else str(sub.status)


def _cycle(sub) -> str:
    return sub.billing_cycle.value if hasattr(sub.billing_cycle, "value") else str(sub.billing_cycle)


def _money(cost: float, currency: str) -> str:
    sign = {"RUB": "₽", "USD": "$", "EUR": "€"}.get(currency or "RUB", currency or "₽")
    amount = f"{cost:g}"
    return f"{amount} {sign}" if sign in ("₽",) else f"{sign}{amount}" if sign in ("$", "€") else f"{amount} {sign}"


def _cycle_label(cycle: Optional[str]) -> str:
    if cycle == "yearly":
        return "в год"
    if cycle == "monthly":
        return "в месяц"
    return "период не указан"


def _visible_subs(db, user_id: int):
    return [s for s in crud.get_all_user_subscriptions(db, user_id) if _status(s) != "deleted"]


def _alias_score(query: str, name: str) -> float:
    if not query or not name:
        return 0
    for group in _ALIAS_GROUPS:
        norms = {_norm(item) for item in group}
        query_hit = query in norms or any(query in item or item in query for item in norms if len(query) >= 4)
        name_hit = name in norms or any(name in item or item in name for item in norms if len(name) >= 4)
        if query_hit and name_hit:
            return 0.93
    return 0


def _score_name(query: str, sub) -> float:
    q = _norm(query)
    if len(q) < 3:
        return 0
    best = 0.0
    for raw in (sub.name, sub.service_name or ""):
        name = _norm(raw)
        if not name:
            continue
        if q == name:
            return 1.0
        if len(q) >= 4 and (q in name or name in q):
            best = max(best, 0.88)
        best = max(best, SequenceMatcher(None, q, name).ratio())
        best = max(best, _alias_score(q, name))
    return best


def _rank_subs(query: str, subs: list) -> list:
    ranked = []
    for sub in subs:
        score = _score_name(query, sub)
        if score >= 0.68:
            ranked.append((score, sub))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return []
    top = ranked[0][0]
    close = [item for item in ranked if item[0] >= top - 0.08]
    return close


def _list_names(subs: list) -> str:
    if not subs:
        return "активных подписок пока нет"
    return ", ".join(f"«{sub.name}»" for sub in subs[:8])


def _extract_cost(text: str, allow_bare: bool) -> Optional[float]:
    if re.search(r"бесплат", text, re.IGNORECASE):
        return 0.0
    matched = re.search(
        r"(\d+[\.,]?\d*)\s*(руб(?:лей|ля|ль)?|₽|rur|rub|usd|долл(?:аров|ара)?|\$|евро|eur|€)",
        text,
        re.IGNORECASE,
    )
    if matched:
        return float(matched.group(1).replace(",", "."))
    if allow_bare and re.fullmatch(r"\s*\d+[\.,]?\d*\s*", text):
        return float(text.strip().replace(",", "."))
    return None


def _extract_currency(text: str) -> Optional[str]:
    low = text.lower()
    if any(token in low for token in ("usd", "долл", "$")):
        return "USD"
    if any(token in low for token in ("eur", "евро", "€")):
        return "EUR"
    if any(token in low for token in ("руб", "₽", "rub")):
        return "RUB"
    return None


def _extract_cycle(text: str) -> Optional[str]:
    low = text.lower().replace("ё", "е")
    monthly = bool(re.search(r"(в месяц|ежемес|помесяч|раз в месяц|/мес|monthly)", low))
    yearly = bool(re.search(r"(в год|на год|раз в год|ежегод|/год|yearly|годов)", low))
    if monthly and not yearly:
        return "monthly"
    if yearly and not monthly:
        return "yearly"
    if monthly:
        return "monthly"
    return None


_MONTH_PATTERNS = (
    (r"январ\w*", 1),
    (r"феврал\w*", 2),
    (r"март\w*|марта", 3),
    (r"апрел\w*", 4),
    (r"ма[йя]", 5),
    (r"июн\w*", 6),
    (r"июл\w*", 7),
    (r"август\w*", 8),
    (r"сентябр\w*", 9),
    (r"октябр\w*", 10),
    (r"ноябр\w*", 11),
    (r"декабр\w*", 12),
)


def _month_from_word(word: str) -> Optional[int]:
    for pattern, number in _MONTH_PATTERNS:
        if re.fullmatch(pattern, word):
            return number
    return None


def _parse_date(text: str) -> Optional[datetime]:
    today = datetime.utcnow()
    low = text.lower()
    if "сегодня" in low:
        return today
    if "завтра" in low:
        return today + timedelta(days=1)
    matched = re.search(r"(\d{1,2})\.\s*(\d{1,2})\.?\s*(\d{4})?", low)
    if matched:
        day = int(matched.group(1))
        month = int(matched.group(2))
        year = int(matched.group(3)) if matched.group(3) else today.year
        try:
            return datetime(year, month, day)
        except ValueError:
            return None
    matched = re.search(
        r"(\d{1,2})\s+(январ\w+|феврал\w+|март\w*|апрел\w+|ма[йя]\b|июн\w+|июл\w+|август\w+|сентябр\w+|октябр\w+|ноябр\w+|декабр\w+)",
        low,
    )
    if matched:
        month = _month_from_word(matched.group(2))
        if month:
            try:
                return datetime(today.year, month, int(matched.group(1)))
            except ValueError:
                return None
    matched = re.search(
        r"(?:начиная\s+с|со|с|в)\s+"
        r"(январ\w+|феврал\w+|март\w*|апрел\w+|ма[йя]\b|июн\w+|июл\w+|август\w+|сентябр\w+|октябр\w+|ноябр\w+|декабр\w+)"
        r"(?:\s+(\d{4}))?",
        low,
    )
    if not matched:
        return None
    month = _month_from_word(matched.group(1))
    if not month:
        return None
    year = int(matched.group(2)) if matched.group(2) else today.year
    return datetime(year, month, 1)


def _mentions_date(text: str) -> bool:
    low = text.lower().replace("ё", "е")
    if re.search(r"\d{1,2}[./]\d{1,2}", low):
        return True
    if any(word in low for word in ("сегодня", "завтра", "начиная", "дат")):
        return True
    return _parse_date(low) is not None and bool(
        re.search(r"\b(с|со|в|до|начиная)\b", low)
    )


def _extract_bound_dates(text: str) -> tuple:
    """Дата начала и окончания, только если человек их назвал. Иначе пусто — в базе останется сегодня."""
    low = text.lower().replace("ё", "е")
    end = None
    start_source = low
    end_match = re.search(r"\bдо\b(.+)", low)
    if end_match:
        end = _parse_date(end_match.group(1))
        start_source = low[: end_match.start()]
    start = None
    if re.search(r"(начиная|\bс\b|\bсо\b|дат)", start_source):
        start = _parse_date(start_source)
    return start, end


def _clean_target(text: str) -> str:
    cleaned = re.sub(
        r"\b(пожалуйста|подписку|подписка|подписки|добавь|добавить|создай|создать|оформи|оформить|"
        r"заведи|удали|удалить|отмени|убери|прекрати|отпишись|отпиши|снеси|"
        r"измени|изменить|редактируй|поменяй|переименуй|стоимость|цену|сумму|"
        r"хочу|нужно|нужна|новую|новый|ещё|еще|на|за)\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\d+[\.,]?\d*\s*(руб(?:лей|ля|ль)?|₽|rur|rub|usd|долл(?:аров|ара)?|\$|евро|eur|€)?",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b(в месяц|в год|на год|ежемесячно|ежегодно|рублей|рубля|руб|бесплатно)\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = _strip_instructions(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip(" .,!?:;-\"'«»")


def _strip_instructions(text: str) -> str:
    """Убирает просьбы вроде «категорию определи», чтобы они не становились названием."""
    cleaned = re.sub(
        r"(категори\w*\s*(определ\w*|выбер\w*|придума\w*|постав\w*|укаж\w*|сам\w*)|"
        r"(определ\w*|выбер\w*|придума\w*|постав\w*)\s+категори\w*|"
        r"сам[ао]?\s+(определ\w*|реши\w*|придума\w*)(\s+категори\w*)?|"
        r"название\s+(нормаль\w*|красив\w*|правильн\w*))",
        " ",
        text or "",
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", cleaned).strip(" .,!?:;-\"'«»,")


def _is_pronoun(text: str) -> bool:
    words = re.findall(r"[A-Za-zА-Яа-яЁё]+", text.lower().replace("ё", "е"))
    return bool(words) and all(word in _PRONOUNS or word in {"подписку", "подписка", "ее", "её"} for word in words)


def _looks_like_command(low: str) -> Optional[str]:
    if any(word in low for word in ("сколько", "трат", "аналитик", "потрат", "расход", "впустую", "статистик")):
        return "analytics"
    if re.search(r"(удали|удалить|убери|отпиши|снеси|прекрати)", low):
        return "delete"
    if re.search(r"\bотмени\b", low) and not re.fullmatch(r"\s*отмени\s*", low):
        return "delete"
    if re.search(r"(измени|изменить|редактиру|поменяй|переимен)", low):
        return "edit"
    if re.search(r"(поставь|поставить|сделай|переведи)", low) and re.search(
        r"(тип|период|категор|дат|ежегод|ежемес|в год|в месяц|названи|статус|активн|просроч)",
        low,
    ):
        return "edit"
    if re.search(r"(добав|создай|создать|оформи|заведи|подключи)", low):
        return "add"
    if re.search(r"(хочу|нужн[ао])\s+подписк", low):
        return "add"
    return None


def _is_greeting(low: str) -> bool:
    return bool(re.search(r"(привет|здравств|добрый|доброе|хай|хелло|помоги|помощь|что умеешь|как дела)", low))


def _is_trivial_memory(text: str) -> bool:
    low = text.lower().strip().replace("ё", "е")
    if _norm(low) in {
        "отмена", "отмени", "привет", "да", "нет", "ок", "стоп", "забудь",
        "первую", "первый", "первая", "вторую", "второй", "третью", "третий",
    }:
        return True
    return bool(_ordinal(low) and len(low.split()) <= 2)


def _is_memory_question(low: str) -> bool:
    return bool(re.search(r"(о ч[её]м|что мы|помнишь|предыдущ|только что|контекст|история|говорили)", low))


def _looks_like_service_name(text: str) -> bool:
    low = text.lower().replace("ё", "е")
    if "?" in text or "!" in text or _is_greeting(low) or _is_memory_question(low):
        return False
    words = [word for word in re.split(r"\s+", text.strip()) if word]
    if not words or len(words) > 4:
        return False
    if re.search(r"\b(что|как|зачем|почему|когда|где|кто|расскажи|можешь|нужно)\b", low):
        return False
    return True


def _reply_uses_context(reply: str, history: list) -> bool:
    previous = " ".join(
        item.get("text", "") for item in history[:-1] if item.get("role") == "user"
    ).lower()
    if not previous.strip():
        return True
    words = re.findall(r"[a-zа-я0-9]{4,}", previous.replace("ё", "е"))
    reply_low = reply.lower().replace("ё", "е")
    return any(word in reply_low for word in words)


def _ordinal(text: str) -> Optional[int]:
    low = text.lower().strip()
    if low in _ORDINALS:
        return _ORDINALS[low]
    matched = re.fullmatch(r"\s*(\d)\s*", low)
    if matched and matched.group(1) in _ORDINALS:
        return _ORDINALS[matched.group(1)]
    for word, index in _ORDINALS.items():
        if re.search(rf"\b{word}\b", low):
            return index
    return None


def _missing_add(pending: dict) -> list:
    missing = []
    if not pending.get("name"):
        missing.append("название")
    if pending.get("cost") is None:
        missing.append("стоимость")
    if not pending.get("cycle"):
        missing.append("период (в месяц или в год)")
    return missing


def _ask_add(pending: dict) -> str:
    missing = _missing_add(pending)
    known = []
    if pending.get("name"):
        known.append(f"«{pending['name']}»")
    if pending.get("cost") is not None:
        known.append(_money(float(pending["cost"]), pending.get("currency") or "RUB"))
    if pending.get("cycle"):
        known.append(_cycle_label(pending["cycle"]))
    if pending.get("category") and pending.get("category") != "Прочее":
        known.append(f"категория {pending['category']}")
    prefix = f"Пока запомнила: {', '.join(known)}. " if known else ""
    if missing == ["название"]:
        return prefix + "Как называется подписка?"
    if missing == ["стоимость", "период (в месяц или в год)"] and pending.get("name"):
        return prefix + f"Сколько стоит «{pending['name']}» и как часто списывается? Например: 299 рублей в месяц."
    if missing == ["период (в месяц или в год)"]:
        return prefix + "Это в месяц или в год?"
    if missing == ["стоимость"]:
        return prefix + "Какая стоимость? Например: 299 рублей."
    return prefix + "Чтобы добавить подписку, напишите название, стоимость и период. Например: Кинопоиск, 299 рублей в месяц."


def _fill_add(pending: dict, text: str) -> dict:
    updated = dict(pending)
    currency = _extract_currency(text)
    if currency:
        updated["currency"] = currency
    cycle = _extract_cycle(text)
    if cycle:
        updated["cycle"] = cycle
    cost = _extract_cost(text, allow_bare=updated.get("name") is not None and updated.get("cost") is None)
    if cost is not None:
        updated["cost"] = cost
    target = _clean_target(text)
    if target and not _is_pronoun(target) and _norm(target) not in _PRONOUNS:
        # Не затираем название голым числом или ответом только про период.
        only_period = _extract_cycle(text) and not _clean_target(re.sub(r"(в месяц|в год|на год|ежемесячно|ежегодно)", " ", text, flags=re.I))
        if not only_period and not re.fullmatch(r"\d+[\.,]?\d*", target):
            if not updated.get("name") or _looks_like_command(text.lower()) == "add":
                updated["name"] = target
            elif updated.get("cost") is None and cost is None and cycle is None:
                updated["name"] = target
    if not updated.get("currency"):
        updated["currency"] = "RUB"
    if updated.get("name"):
        updated["name"] = _strip_instructions(updated["name"]) or None
    return updated


def _parse_json_blob(text: Optional[str]) -> Optional[dict]:
    if not text:
        return None
    matched = re.search(r"\{.*\}", text, re.DOTALL)
    if not matched:
        return None
    try:
        data = json.loads(matched.group(0))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _plausible_name(name: str, source: str) -> bool:
    cleaned = _strip_instructions(name)
    if not cleaned or len(cleaned) > 40:
        return False
    low = cleaned.lower()
    if any(word in low for word in ("категор", "определ", "подписк", "добав", "руб")):
        return False
    if len(cleaned.split()) > 4:
        return False
    if _norm(cleaned) == _norm(source):
        return False
    return True


def _interpret_fields(text: str, pending: dict) -> dict:
    """Просит модель понять смысл реплики, а не скопировать её дословно."""
    known = {
        key: pending.get(key)
        for key in ("name", "cost", "currency", "cycle", "category")
        if pending.get(key) not in (None, "")
    }
    system = (
        "Ты разбираешь одну реплику человека, который ведёт список подписок. "
        "Верни только JSON без пояснений и без markdown. "
        "Смысл важнее формулировки: не копируй фразу, выдели из неё факты. "
        "name — общепринятое название сервиса, с обычным написанием, а не обрывок фразы. "
        "Если человек назвал сервис разговорно, запиши имя так, как оно обычно выглядит. "
        "cost — число или null. currency — RUB, USD или EUR, либо null. "
        "cycle — monthly, yearly или null, если период в реплике не назван. "
        "category — короткая категория по типу сервиса: Музыка, Видео, Облако, Софт, Игры, "
        "Образование, Новости, Связь или Прочее. "
        "start_date — дата начала YYYY-MM-DD, если человек назвал день или месяц, иначе null. "
        "Не подставляй сегодняшнюю дату, если её не просили. "
        "Если человек просит определить категорию или не назвал её, выбери категорию сам по смыслу сервиса. "
        "Просьбы вроде «категорию определи», «сам реши», «добавь подписку» в поля не записывай. "
        "Чего в реплике нет — ставь null и не выдумывай цену, период или дату. "
        f"Уже известно и это можно не повторять: {json.dumps(known, ensure_ascii=False)}."
    )
    raw = _call_yandex_gpt(system, [{"role": "user", "text": text}])
    data = _parse_json_blob(raw) or {}
    parsed: dict = {}
    name = data.get("name")
    if isinstance(name, str) and _plausible_name(name, text):
        parsed["name"] = name.strip()
    cost = data.get("cost")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        parsed["cost"] = float(cost)
    currency = str(data.get("currency") or "").upper()
    if currency in {"RUB", "USD", "EUR"}:
        parsed["currency"] = currency
    cycle = data.get("cycle")
    if cycle in {"monthly", "yearly"}:
        parsed["cycle"] = cycle
    category = data.get("category")
    if isinstance(category, str):
        category = _strip_instructions(category).strip()
        if category and len(category) <= 24 and "категор" not in category.lower():
            parsed["category"] = category[:1].upper() + category[1:]
    start_date = data.get("start_date")
    if isinstance(start_date, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", start_date):
        parsed["start_date"] = start_date
    return parsed


def _absorb(pending: dict, text: str) -> dict:
    """Числа и период берёт из фразы, название и категорию понимает модель."""
    updated = _fill_add(dict(pending), text)
    understood = _interpret_fields(text, pending)
    if understood.get("name"):
        updated["name"] = understood["name"]
    if understood.get("category"):
        updated["category"] = understood["category"]
    if not updated.get("category"):
        updated["category"] = pending.get("category") or "Прочее"
    start, end = _extract_bound_dates(text)
    if start:
        updated["start_date"] = start.isoformat()
    elif understood.get("start_date") and _mentions_date(text):
        updated["start_date"] = understood["start_date"]
    if end:
        updated["end_date"] = end.isoformat()
    return updated


def _analytics_reply(db, user_id: int) -> AIResponse:
    active = [s for s in _visible_subs(db, user_id) if _status(s) == "active"]
    if not active:
        return AIResponse(reply="Активных подписок пока нет, расходов нет.", action="analytics")
    totals: dict = {}
    for sub in active:
        share = sub.cost if _cycle(sub) == "monthly" else sub.cost / 12.0
        totals[sub.currency or "RUB"] = totals.get(sub.currency or "RUB", 0) + share
    rendered = ", ".join(f"{_money(value, currency)}/мес" for currency, value in totals.items())
    names = ", ".join(sub.name for sub in active[:6])
    return AIResponse(
        reply=(
            f"Сейчас на активные подписки уходит {rendered}.\n"
            f"Это: {names}.\n"
            "Если какой-то сервис почти не открываете, его можно удалить — напишите название, даже приблизительно."
        ),
        action="analytics",
        action_data={"by_currency": totals},
    )


def _as_datetime(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def _collect_updates(text: str) -> dict:
    """Все поля, которые человек реально назвал. Пустой словарь — ничего менять не просили."""
    updates: dict = {}
    cycle = _extract_cycle(text)
    if cycle:
        updates["billing_cycle"] = cycle
    cost = _extract_cost(text, allow_bare=False)
    if cost is not None:
        updates["cost"] = cost
        currency = _extract_currency(text)
        if currency:
            updates["currency"] = currency
    start, end = _extract_bound_dates(text)
    if start:
        updates["start_date"] = start
    if end:
        updates["end_date"] = end
    category_named = re.search(
        r"категори\w*\s+([A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё\-]{1,24})",
        text,
        re.IGNORECASE,
    )
    if category_named and category_named.group(1).lower() not in {"определи", "выбери", "сама", "сам", "пожалуйста"}:
        updates["category"] = category_named.group(1)[:1].upper() + category_named.group(1)[1:]
    elif re.search(r"категори\w*.{0,20}(определ|сам)", text, re.IGNORECASE):
        understood = _interpret_fields(text, {})
        if understood.get("category"):
            updates["category"] = understood["category"]
    if re.search(r"просроч", text, re.IGNORECASE):
        updates["status"] = "expired"
    elif re.search(r"\bактивн", text, re.IGNORECASE):
        updates["status"] = "active"
    renamed = re.search(
        r"(?:переимен\w*|назови|название)\s+(?:в|на)?\s*[«\"]?([A-Za-zА-Яа-яЁё0-9][^,.]{1,40})",
        text,
        re.IGNORECASE,
    )
    if renamed:
        title = renamed.group(1).strip(" «».")
        if _plausible_name(title, text):
            updates["name"] = title
            updates["service_name"] = title
    if not updates:
        bare = _extract_cost(text, allow_bare=True)
        if bare is not None and re.fullmatch(r"\s*\d+[\.,]?\d*\s*(руб\w*|₽|rub|usd|\$|eur|€)?\s*", text, re.IGNORECASE):
            updates["cost"] = bare
    return updates


def _describe_updates(name: str, updates: dict) -> str:
    parts = []
    if updates.get("name"):
        parts.append(f"название «{updates['name']}»")
    if "cost" in updates:
        parts.append(_money(float(updates["cost"]), updates.get("currency") or "RUB"))
    if updates.get("billing_cycle"):
        parts.append(_cycle_label(updates["billing_cycle"]))
    if updates.get("category"):
        parts.append(f"категория {updates['category']}")
    if updates.get("start_date"):
        parts.append("с " + _as_datetime(updates["start_date"]).strftime("%d.%m.%Y"))
    if updates.get("end_date"):
        parts.append("до " + _as_datetime(updates["end_date"]).strftime("%d.%m.%Y"))
    if updates.get("status"):
        labels = {"active": "активная", "expired": "просроченная", "deleted": "удалённая"}
        parts.append(labels.get(updates["status"], updates["status"]))
    detail = ", ".join(parts) if parts else "без новых полей"
    return f"Обновила «{name}»: {detail}."


def _apply_subscription_update(db, user_id: int, sub, text: str):
    updates = _collect_updates(text)
    if not updates:
        return None
    payload = dict(updates)
    updated = crud.update_subscription(db, sub.id, user_id, SubscriptionUpdate(**payload))
    return updated


def _create_from_pending(db, user_id: int, pending: dict) -> AIResponse:
    start = _as_datetime(pending.get("start_date"))
    sub = crud.create_subscription(
        db,
        SubscriptionCreate(
            name=pending["name"],
            service_name=pending.get("service_name") or pending["name"],
            cost=float(pending["cost"]),
            currency=pending.get("currency") or "RUB",
            billing_cycle=pending["cycle"],
            start_date=start or datetime.utcnow(),
            end_date=_as_datetime(pending.get("end_date")),
            status="active",
            category=pending.get("category") or "Прочее",
        ),
        user_id,
    )
    when = ""
    if sub.start_date and abs((sub.start_date - datetime.utcnow()).total_seconds()) > 36 * 3600:
        when = f", с {sub.start_date.strftime('%d.%m.%Y')}"
    return AIResponse(
        reply=(
            f"Добавила «{sub.name}» — {_money(sub.cost, sub.currency)} {_cycle_label(_cycle(sub))}{when}."
        ),
        action="add",
        action_data={"subscription_id": sub.id, "name": sub.name},
    )


def _delete_sub(db, user_id: int, sub, reason: str) -> AIResponse:
    crud.set_subscription_status(db, sub.id, user_id, "deleted")
    return AIResponse(
        reply=f"Удалила «{sub.name}». {reason}".strip(),
        action="delete",
        action_data={"subscription_id": sub.id, "name": sub.name},
    )


def _chat_reply(history: list, subs: list, pending: Optional[dict]) -> AIResponse:
    catalog = _list_names(subs)
    transcript = "\n".join(
        f"{'Пользователь' if item.get('role') == 'user' else 'Алиса'}: {item.get('text', '')}"
        for item in history[-12:]
    )
    pending_note = ""
    if pending and pending.get("intent") == "add":
        pending_note = " Сейчас ждёшь данные, чтобы закончить добавление: " + _ask_add(pending)
    system = (
        "Ты — Алиса, помощник приложения SubTrack. Отвечай только на последнюю реплику, "
        "но обязательно учитывай историю ниже: не здоровайся заново и не забывай, о чём уже договорились. "
        "Если пользователь просто говорит «привет» в середине разговора, коротко напомни последнюю тему. "
        "Ты умеешь только помогать с подписками: добавить, изменить стоимость, удалить и показать расходы. "
        "Не пиши, что подписка уже добавлена или удалена — это делает программа. "
        "Отвечай по-русски, коротко и по-человечески. "
        f"Подписки пользователя: {catalog}.{pending_note}\n\n"
        f"История диалога:\n{transcript}\n"
        "Не повторяй предыдущую реплику Алисы и не цитируй служебные подсказки."
    )
    last = (history[-1]["text"] if history else "").lower().replace("ё", "е")
    earlier_users = [item["text"] for item in history[:-1] if item.get("role") == "user"]
    meaningful = [
        item for item in earlier_users
        if not _is_trivial_memory(item) and not _is_memory_question(item.lower())
    ]
    if _is_greeting(last) and not meaningful:
        return AIResponse(
            reply=(
                "Давайте. Напишите сервис своими словами — я пойму название, цену и категорию. "
                "Если не скажете, как часто списывают деньги, спрошу только это."
            ),
            action="chat",
        )
    gpt = _call_yandex_gpt(system, history)
    previous_bot = next(
        (item.get("text") or "" for item in reversed(history[:-1]) if item.get("role") != "user"),
        "",
    )
    if gpt and previous_bot and SequenceMatcher(None, gpt, previous_bot).ratio() > 0.72:
        gpt = None
    if gpt:
        needs_context = _is_greeting(last) or _is_memory_question(last)
        if not needs_context or _reply_uses_context(gpt, history):
            return AIResponse(reply=gpt, action="chat")
    earlier = [item["text"] for item in history[:-1] if item.get("role") == "user"]
    if _is_memory_question(last):
        if not earlier:
            return AIResponse(reply="Пока в этом диалоге только текущая реплика. Могу помочь с подписками.", action="chat")
        remembered = [item for item in earlier if not _is_trivial_memory(item)]
        recent = "; ".join(f"«{item}»" for item in (remembered or earlier)[-4:])
        return AIResponse(
            reply=f"В этом разговоре вы писали: {recent}. Могу продолжить: добавить, удалить или показать расходы.",
            action="chat",
        )

    last = (history[-1]["text"] if history else "").lower()
    earlier = [item["text"] for item in history[:-1] if item.get("role") == "user"]
    if _is_greeting(last):
        meaningful = [
            item for item in earlier
            if not _is_trivial_memory(item) and not _is_memory_question(item.lower())
        ]
        if meaningful:
            return AIResponse(
                reply=(
                    f"Привет. Я помню, что до этого вы писали: «{meaningful[-1]}». "
                    "Могу добавить подписку, удалить похожую по названию или показать расходы."
                ),
                action="chat",
            )
        if earlier:
            return AIResponse(
                reply="Привет. Наш диалог на месте — можем добавить подписку, удалить её или показать расходы.",
                action="chat",
            )
        return AIResponse(
            reply=(
                "Давайте. Напишите сервис своими словами — я пойму название, цену и категорию. "
                "Если не скажете, как часто списывают деньги, спрошу только это."
            ),
            action="chat",
        )
    if pending:
        return AIResponse(reply=_ask_add(pending) if pending.get("intent") == "add" else "Уточните, пожалуйста, что сделать.", action="chat")
    if earlier:
        return AIResponse(
            reply=(
                f"Я на связи и помню диалог. Последнее, о чём вы писали: «{earlier[-1]}». "
                f"Сейчас в списке: {catalog}. Добавить, удалить или показать расходы?"
            ),
            action="chat",
        )
    return AIResponse(
        reply=(
            "Могу вести подписки и помню этот разговор. "
            "Например: «добавь Кинопоиск», а в следующем сообщении — «299 рублей в месяц». "
            "Или «удали кинопоиск», даже если в списке название чуть другое."
        ),
        action="chat",
    )


def _handle_turn(user_id: int, message: str, state: dict, db) -> AIResponse:
    text = message.strip()
    low = text.lower().replace("ё", "е")
    pending = state.get("pending")
    subs = _visible_subs(db, user_id)
    focus_id = state.get("focus_subscription_id")
    focus_name = state.get("focus_name")

    def remember(sub):
        state["focus_subscription_id"] = sub.id
        state["focus_name"] = sub.name

    def clear_pending():
        state["pending"] = None

    if low in _NO or re.fullmatch(r"(отмена|отмени|стоп|забудь|новый диалог|сбрось диалог)", low):
        if low in {"забудь", "новый диалог", "сбрось диалог"}:
            state["history"] = state["history"][-1:]
            clear_pending()
            return AIResponse(reply="Хорошо, начала диалог заново. Чем помочь с подписками?", action="chat")
        if pending:
            clear_pending()
            return AIResponse(reply="Хорошо, это действие отменила. Можем начать другое.", action="chat")

    if pending and pending.get("intent") == "confirm_delete" and low in _YES:
        sub = next((item for item in subs if item.id == pending.get("subscription_id")), None)
        clear_pending()
        if not sub:
            return AIResponse(reply="Этой подписки уже нет в списке.")
        remember(sub)
        return _delete_sub(db, user_id, sub, "Название было похоже, поэтому убрала её.")

    if pending and pending.get("intent") == "choose":
        sub = next((item for item in subs if item.id == pending.get("subscription_id")), None)
        bare_cost = _extract_cost(text, allow_bare=True)
        names_another = bool(_clean_target(text)) and _looks_like_command(low) is None
        if sub and bare_cost is not None and not names_another and _looks_like_command(low) in {None, "edit"}:
            clear_pending()
            updated = crud.update_subscription(db, sub.id, user_id, SubscriptionUpdate(cost=bare_cost))
            remember(updated)
            return AIResponse(
                reply=f"Обновила «{updated.name}»: теперь {_money(updated.cost, updated.currency)}.",
                action="edit",
                action_data={"subscription_id": updated.id},
            )
        if sub and low in _YES:
            return AIResponse(
                reply=(
                    f"«{sub.name}» уже в списке, {_money(sub.cost, sub.currency)} {_cycle_label(_cycle(sub))}. "
                    "Удалить, изменить стоимость или добавить ещё одну?"
                )
            )
        clear_pending()

    if pending and pending.get("intent") == "delete" and pending.get("candidates"):
        index = _ordinal(text)
        chosen = None
        if index and 1 <= index <= len(pending["candidates"]):
            chosen_id = pending["candidates"][index - 1]["id"]
            chosen = next((item for item in subs if item.id == chosen_id), None)
        else:
            ranked = _rank_subs(_clean_target(text) or text, subs)
            ids = {item["id"] for item in pending["candidates"]}
            ranked = [item for item in ranked if item[1].id in ids]
            if len(ranked) == 1:
                chosen = ranked[0][1]
        if chosen:
            clear_pending()
            remember(chosen)
            return _delete_sub(db, user_id, chosen, "")
        names = "; ".join(
            f"{i + 1}) {item['name']}"
            + (f", {_money(item['cost'], item.get('currency') or 'RUB')}" if item.get("cost") is not None else "")
            for i, item in enumerate(pending["candidates"])
        )
        return AIResponse(reply=f"Не поняла, какую именно. Напишите номер: {names}.")

    command = _looks_like_command(low)
    slot_fill = (
        pending
        and pending.get("intent") in {"add", "edit"}
        and command is None
        and not _is_greeting(low)
    )
    if slot_fill and pending["intent"] == "add":
        state["pending"] = _absorb(pending, text)
        parsed = _parse_date(text)
        if parsed:
            state["pending"]["start_date"] = parsed.isoformat()
        if not _missing_add(state["pending"]):
            ready = state["pending"]
            clear_pending()
            created = _create_from_pending(db, user_id, ready)
            created_sub_id = (created.action_data or {}).get("subscription_id")
            created_name = (created.action_data or {}).get("name")
            state["focus_subscription_id"] = created_sub_id
            state["focus_name"] = created_name
            return created
        return AIResponse(reply=_ask_add(state["pending"]), action="clarify", action_data=state["pending"])

    if slot_fill and pending["intent"] == "edit":
        sub = next((item for item in subs if item.id == pending.get("subscription_id")), None)
        if not sub:
            clear_pending()
            return AIResponse(reply="Не нашла эту подписку, возможно её уже удалили.")
        updated = _apply_subscription_update(db, user_id, sub, text)
        if updated is None:
            return AIResponse(
                reply=(
                    f"Что поменять у «{sub.name}»: стоимость, период, категорию, "
                    "дату начала, дату окончания или название?"
                ),
                action="clarify",
            )
        clear_pending()
        remember(updated)
        return AIResponse(
            reply=_describe_updates(updated.name, _collect_updates(text)),
            action="edit",
            action_data={"subscription_id": updated.id},
        )

    if command == "analytics":
        clear_pending()
        reply = _analytics_reply(db, user_id)
        active = [s for s in subs if _status(s) == "active"]
        if len(active) == 1:
            remember(active[0])
        return reply

    if command == "delete":
        clear_pending()
        target = _clean_target(text)
        if not target or _is_pronoun(target):
            if focus_id:
                sub = next((item for item in subs if item.id == focus_id), None)
                if sub:
                    remember(sub)
                    return _delete_sub(db, user_id, sub, f"Речь шла про «{sub.name}», её и убрала.")
            if len(subs) == 1:
                remember(subs[0])
                return _delete_sub(db, user_id, subs[0], "В списке была одна подписка.")
            return AIResponse(reply=f"Какую удалить? Сейчас есть: {_list_names(subs)}.")
        ranked = _rank_subs(target, subs)
        if len(ranked) == 1:
            sub = ranked[0][1]
            remember(sub)
            note = "" if _norm(target) == _norm(sub.name) else f"Совпадение с «{target}» неточное, но это она."
            return _delete_sub(db, user_id, sub, note)
        if len(ranked) > 1:
            candidates = [
                {"id": sub.id, "name": sub.name, "cost": sub.cost, "currency": sub.currency or "RUB"}
                for _score, sub in ranked[:5]
            ]
            state["pending"] = {"intent": "delete", "candidates": candidates}
            names = "; ".join(
                f"{i + 1}) {item['name']}"
                + (f", {_money(item['cost'], item.get('currency') or 'RUB')}" if item.get("cost") is not None else "")
                for i, item in enumerate(candidates)
            )
            return AIResponse(reply=f"Нашла несколько похожих. Какую удалить? {names}", action="clarify")
        return AIResponse(reply=f"Похожей на «{target}» нет. Сейчас в списке: {_list_names(subs)}.")

    if command == "edit":
        held = state.get("pending") if (state.get("pending") or {}).get("intent") == "edit" else None
        clear_pending()
        target = _clean_target(text)
        target = re.sub(
            r"\b(поставь|поставить|сделай|переведи|тип|период)\b",
            " ",
            target,
            flags=re.IGNORECASE,
        )
        target = re.sub(r"\s+", " ", target).strip()
        generic = {"тип", "период", "категория", "категорию", "дата", "дату", "стоимость", "цену", "название", "подписка", "подписку"}
        sub = None
        if not target or _is_pronoun(target) or _norm(target) in generic or all(_norm(word) in generic for word in target.split()):
            held_id = (held or {}).get("subscription_id") or focus_id
            sub = next((item for item in subs if item.id == held_id), None)
        else:
            ranked = _rank_subs(target, subs)
            if len(ranked) == 1:
                sub = ranked[0][1]
            elif len(ranked) > 1:
                names = ", ".join(f"«{item[1].name}»" for item in ranked[:5])
                return AIResponse(reply=f"Нашла несколько похожих: {names}. Напишите точнее, какую изменить.")
        if not sub:
            return AIResponse(reply=f"Не нашла такую подписку. Сейчас есть: {_list_names(subs)}.")
        remember(sub)
        updated = _apply_subscription_update(db, user_id, sub, text)
        if updated is None:
            state["pending"] = {"intent": "edit", "subscription_id": sub.id, "name": sub.name}
            return AIResponse(
                reply=(
                    f"Нашла «{sub.name}». Что поменять: стоимость, период, категорию, "
                    "дату начала, дату окончания или название?"
                ),
                action="clarify",
            )
        remember(updated)
        return AIResponse(
            reply=_describe_updates(updated.name, _collect_updates(text)),
            action="edit",
            action_data={"subscription_id": updated.id},
        )

    if command is None and (_is_greeting(low) or _is_memory_question(low)):
        if pending and pending.get("intent") == "add" and _is_greeting(low):
            return AIResponse(reply="Привет. Мы как раз добавляем подписку. " + _ask_add(pending), action="chat")
        return _chat_reply(state.get("history") or [], subs, pending)

    if command == "add" or (_extract_cost(text, allow_bare=False) is not None and _clean_target(text)):
        draft = _absorb({"intent": "add", "name": None, "cost": None, "cycle": None, "currency": "RUB"}, text)
        if not draft.get("name") and focus_name and re.search(r"(ещ[её]|такую же|такую|её|ее)", low):
            draft["name"] = focus_name
        parsed = _parse_date(text)
        if parsed:
            draft["start_date"] = parsed.isoformat()
        if not draft.get("name"):
            state["pending"] = draft
            return AIResponse(reply=_ask_add(draft), action="clarify")
        ranked = _rank_subs(draft["name"], subs)
        similar = ranked[0][1] if len(ranked) == 1 and _score_name(draft["name"], ranked[0][1]) >= 0.9 else None
        if _missing_add(draft):
            state["pending"] = draft
            if similar and command == "add":
                remember(similar)
                return AIResponse(
                    reply=(
                        f"«{similar.name}» уже есть ({_money(similar.cost, similar.currency)} {_cycle_label(_cycle(similar))}). "
                        f"Если нужна ещё одна — {_ask_add(draft)[0].lower()}{_ask_add(draft)[1:]}"
                    ),
                    action="clarify",
                    action_data=draft,
                )
            return AIResponse(reply=_ask_add(draft), action="clarify", action_data=draft)
        clear_pending()
        created = _create_from_pending(db, user_id, draft)
        state["focus_subscription_id"] = (created.action_data or {}).get("subscription_id")
        state["focus_name"] = (created.action_data or {}).get("name")
        return created

    target = _clean_target(text)
    if target and _looks_like_service_name(target) and not _is_pronoun(target):
        ranked = _rank_subs(target, subs)
        if len(ranked) == 1:
            sub = ranked[0][1]
            remember(sub)
            state["pending"] = {"intent": "choose", "subscription_id": sub.id, "name": sub.name}
            return AIResponse(
                reply=(
                    f"Нашла «{sub.name}» — {_money(sub.cost, sub.currency)} {_cycle_label(_cycle(sub))}. "
                    "Удалить, изменить стоимость или это новая подписка?"
                ),
                action="clarify",
            )
        if len(ranked) > 1:
            names = ", ".join(f"«{item[1].name}»" for item in ranked[:5])
            return AIResponse(reply=f"Под это похожи несколько подписок: {names}. Что с ними сделать?")
        # Новое название без команды не создаёт подписку, пока нет цены и периода.
        draft = {"intent": "add", "name": target, "cost": None, "cycle": None, "currency": "RUB"}
        state["pending"] = draft
        state["focus_name"] = target
        return AIResponse(
            reply=(
                f"«{target}» в списке нет, сама я её пока не добавляю. "
                "Если это новая подписка, напишите стоимость и период, например: 299 рублей в месяц."
            ),
            action="clarify",
            action_data=draft,
        )

    return _chat_reply(state.get("history") or [], subs, state.get("pending"))


def _load_state(user_id: int, db, client_history: Optional[list]) -> dict:
    row = crud.get_dialog_state(db, user_id)
    history = []
    pending = None
    focus_id = None
    focus_name = None
    if row is not None:
        try:
            history = json.loads(row.history or "[]")
        except json.JSONDecodeError:
            history = []
        if row.pending:
            try:
                pending = json.loads(row.pending)
            except json.JSONDecodeError:
                pending = None
        focus_id = row.focus_subscription_id
        focus_name = row.focus_name
    if not history and client_history:
        for item in client_history[-_HISTORY_LIMIT:]:
            text = (item.get("text") or "").strip()
            if not text:
                continue
            role = "assistant" if item.get("role") in ("assistant", "bot") else "user"
            history.append({"role": role, "text": text})
    return {
        "history": history,
        "pending": pending,
        "focus_subscription_id": focus_id,
        "focus_name": focus_name,
    }


def _save_state(user_id: int, db, state: dict):
    history = state.get("history") or []
    history = history[-_HISTORY_LIMIT:]
    pending = state.get("pending")
    crud.save_dialog_state(
        db,
        user_id,
        json.dumps(history, ensure_ascii=False),
        json.dumps(pending, ensure_ascii=False) if pending else None,
        state.get("focus_subscription_id"),
        state.get("focus_name"),
    )


def get_history(user_id: int, db) -> list:
    state = _load_state(user_id, db, None)
    return state["history"]


def process_ai_message(user_id: int, message: str, db, client_history: Optional[list] = None) -> AIResponse:
    """Один ход диалога с памятью предыдущих реплик и незаконченного действия."""
    state = _load_state(user_id, db, client_history)
    state["history"] = (state.get("history") or []) + [{"role": "user", "text": message.strip()}]
    try:
        result = _handle_turn(user_id, message, state, db)
    except Exception as exc:
        result = AIResponse(reply=f"Не получилось выполнить действие: {exc}", success=False)
    state["history"] = (state.get("history") or []) + [{"role": "assistant", "text": result.reply}]
    _save_state(user_id, db, state)
    return result


def alice_webhook_handler(payload: dict, db) -> dict:
    """Формат ответа, совместимый с Яндекс Диалогами (Алиса)."""
    request = payload.get("request", {})
    session = payload.get("session", {})
    alice_user_id = session.get("user_id", "anonymous")
    utterance = (request.get("command") or request.get("original_utterance") or "").strip()

    if session.get("new") and not utterance:
        text = (
            "Привет! Я помню разговор в рамках навыка. "
            "Скажите, например: добавь подписку Кинопоиск, а потом цену и период."
        )
    else:
        user = crud.get_or_create_user_by_alice_id(db, alice_user_id)
        if user is None:
            text = "Не вижу пользователя Яндекса. Откройте навык из авторизованного аккаунта."
        elif not utterance:
            text = "Скажите, что сделать с подписками. Я помню, на чём мы остановились."
        else:
            text = process_ai_message(user.id, utterance, db).reply

    return {
        "response": {"text": text, "end_session": False},
        "session": session,
        "version": payload.get("version", "1.0"),
    }
