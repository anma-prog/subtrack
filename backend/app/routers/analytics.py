from datetime import datetime
from typing import List
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud
from ..deps import get_current_user, get_db
from ..schemas import SpendingSummary, MonthlySpending, SubscriptionHistoryItem, MonthlySubscriptionHistory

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

    # --- Текущий месяц: только АКТИВНЫЕ подписки ---
    active_subs = [s for s in relevant if s.status == "active"]
    monthly_total = sum(s.cost for s in active_subs if s.billing_cycle == "monthly")
    yearly_total = sum(s.cost for s in active_subs if s.billing_cycle == "yearly") / 12.0
    total_per_month = monthly_total + yearly_total

    # --- Исторические месяцы: все подписки (активные + истёкшие) за период их действия ---
    by_month: dict = defaultdict(float)
    for s in relevant:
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
            share = s.cost if s.billing_cycle == "monthly" else s.cost / 12.0
            by_month[month_str] += share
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
        share = s.cost if s.billing_cycle == "monthly" else s.cost / 12.0
        by_cat[s.category or "Прочее"] += share

    return SpendingSummary(
        monthly_total=round(total_per_month, 2),
        yearly_total=round(total_per_month * 12, 2),
        by_month=by_month_list,
        by_category=[{"category": k, "total": round(v, 2)} for k, v in by_cat.items()],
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
