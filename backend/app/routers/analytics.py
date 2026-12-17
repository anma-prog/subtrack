from datetime import datetime
from typing import List
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud
from ..deps import get_current_user, get_db
from ..schemas import (
    CurrencySpending,
    SpendingSummary,
    MonthlySpending,
    SubscriptionHistoryItem,
    MonthlySubscriptionHistory,
)

router = APIRouter()


def _month_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


@router.get("", response_model=SpendingSummary)
def get_analytics(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Учитываем ВСЕ подписки пользователя (активные и истёкшие), кроме удалённых
    subs = crud.get_all_user_subscriptions(db, current_user.id)
    relevant = [s for s in subs if s.status in ("active", "expired")]
    now = datetime.utcnow()
    current_month_key = now.strftime("%Y-%m")

    # --- Текущий месяц: только АКТИВНЫЕ подписки, отдельно по валютам ---
    active_subs = [s for s in relevant if s.status == "active"]

    def _monthly_share(sub) -> float:
        cycle = sub.billing_cycle.value if hasattr(sub.billing_cycle, "value") else sub.billing_cycle
        return sub.cost if cycle == "monthly" else sub.cost / 12.0

    per_currency: dict = defaultdict(float)
    for s in active_subs:
        per_currency[s.currency or "RUB"] += _monthly_share(s)

    by_currency = [
        CurrencySpending(
            currency=currency,
            monthly_total=round(total, 2),
            yearly_total=round(total * 12, 2),
        )
        for currency, total in sorted(per_currency.items())
    ]
    if len(by_currency) == 1:
        total_per_month = by_currency[0].monthly_total
    else:
        total_per_month = round(per_currency.get("RUB", 0.0), 2)

    currencies = {(s.currency or "RUB") for s in active_subs}
    mixed_currencies = len(currencies) > 1
    chart_subs = [
        s for s in relevant if not mixed_currencies or (s.currency or "RUB") == "RUB"
    ]

    # --- Исторические месяцы: подписки за период их действия ---
    by_month: dict = defaultdict(float)
    for s in chart_subs:
        start = s.start_date
        if s.end_date:
            end = s.end_date
        elif s.status == "active":
            end = now
        else:
            end = start

        cursor = start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_cursor = end.replace(day=1, hour=0, minute=0, microsecond=0)
        while cursor <= end_cursor:
            month_str = cursor.strftime("%Y-%m")
            # Текущий месяц учитываем только для активных подписок
            if month_str == current_month_key and s.status != "active":
                if cursor.month == 12:
                    cursor = cursor.replace(year=cursor.year + 1, month=1)
                else:
                    cursor = cursor.replace(month=cursor.month + 1)
                continue
            by_month[month_str] += _monthly_share(s)
            if cursor.month == 12:
                cursor = cursor.replace(year=cursor.year + 1, month=1)
            else:
                cursor = cursor.replace(month=cursor.month + 1)

    by_month_list = [
        MonthlySpending(month=k, total=round(v, 2)) for k, v in sorted(by_month.items())
    ]

    by_cat: dict = defaultdict(float)
    # Категории считаем только по активным подпискам
    for s in active_subs:
        label = s.category or "Прочее"
        if mixed_currencies:
            label = f"{label} · {s.currency or 'RUB'}"
        by_cat[label] += _monthly_share(s)

    return SpendingSummary(
        monthly_total=round(total_per_month, 2),
        yearly_total=round(total_per_month * 12, 2),
        by_month=by_month_list,
        by_category=[{"category": k, "total": round(v, 2)} for k, v in by_cat.items()],
        by_currency=by_currency,
    )


@router.get("/history", response_model=List[MonthlySubscriptionHistory])
def get_subscription_history(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Помесячный список подписок, которые были активны в каждый месяц (история)."""
    subs = crud.get_all_user_subscriptions(db, current_user.id)
    relevant = [s for s in subs if s.status in ("active", "expired")]
    now = datetime.utcnow()

    monthly_subs: dict = defaultdict(list)

    for s in relevant:
        start = s.start_date
        if s.end_date:
            end = s.end_date
        elif s.status == "active":
            end = now
        else:
            end = start

        cursor = start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_cursor = end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        while cursor <= end_cursor:
            month_str = cursor.strftime("%Y-%m")
            monthly_subs[month_str].append(
                SubscriptionHistoryItem(
                    id=s.id,
                    name=s.name,
                    cost=s.cost,
                    currency=s.currency,
                    status=s.status,
                )
            )
            if cursor.month == 12:
                cursor = cursor.replace(year=cursor.year + 1, month=1)
            else:
                cursor = cursor.replace(month=cursor.month + 1)

    return [
        MonthlySubscriptionHistory(month=k, subscriptions=v)
        for k, v in sorted(monthly_subs.items())
    ]
