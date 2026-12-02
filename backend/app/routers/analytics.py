from datetime import datetime
from typing import List
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud
from ..deps import get_current_user, get_db
from ..schemas import SpendingSummary, MonthlySpending


def _month_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


@router.get("", response_model=SpendingSummary)
def get_analytics(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    subs = crud.get_all_user_subscriptions(db, current_user.id)
    active = [s for s in subs if s.status == "active"]

    monthly_total = sum(s.cost for s in active if s.billing_cycle == "monthly")
    yearly_total = sum(s.cost for s in active if s.billing_cycle == "yearly") / 12.0
    total_per_month = monthly_total + yearly_total

    by_month: dict = defaultdict(float)
    for s in active:
        key = _month_key(s.start_date)
        # распределяем стоимость по месяцам действия (упрощённо — текущий месяц)
        by_month[key] += s.cost if s.billing_cycle == "monthly" else s.cost / 12.0

    by_month_list = [
        MonthlySpending(month=k, total=round(v, 2)) for k, v in sorted(by_month.items())
    ]

    by_cat: dict = defaultdict(float)
    for s in active:
        by_cat[s.category or "Прочее"] += s.cost if s.billing_cycle == "monthly" else s.cost / 12.0

    return SpendingSummary(
        monthly_total=round(total_per_month, 2),
        yearly_total=round(total_per_month * 12, 2),
        by_month=by_month_list,
        by_category=[{"category": k, "total": round(v, 2)} for k, v in by_cat.items()],
    )
