from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- User ----------
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=72)


class UserRead(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None


# ---------- Subscription ----------
class SubscriptionBase(BaseModel):
    name: str
    service_name: str
    cost: float
    currency: str = "RUB"
    billing_cycle: Literal["monthly", "yearly"] = "monthly"
    start_date: datetime
    end_date: Optional[datetime] = None
    status: Literal["active", "expired", "deleted"] = "active"
    category: Optional[str] = None


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionUpdate(BaseModel):
    name: Optional[str] = None
    service_name: Optional[str] = None
    cost: Optional[float] = None
    currency: Optional[str] = None
    billing_cycle: Optional[Literal["monthly", "yearly"]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[Literal["active", "expired", "deleted"]] = None
    category: Optional[str] = None


class SubscriptionRead(SubscriptionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ---------- Analytics ----------
class MonthlySpending(BaseModel):
    month: str  # YYYY-MM
    total: float


class CurrencySpending(BaseModel):
    currency: str
    monthly_total: float
    yearly_total: float


class SpendingSummary(BaseModel):
    monthly_total: float
    yearly_total: float
    by_month: List[MonthlySpending]
    by_category: List[dict]
    by_currency: List[CurrencySpending] = []


class SubscriptionHistoryItem(BaseModel):
    id: int
    name: str
    cost: float
    currency: str
    status: str


class MonthlySubscriptionHistory(BaseModel):
    month: str
    subscriptions: List[SubscriptionHistoryItem]


# ---------- AI ----------
class ChatTurn(BaseModel):
    role: str
    text: str


class AIRequest(BaseModel):
    message: str
    history: Optional[List[ChatTurn]] = None


class AIResponse(BaseModel):
    reply: str
    action: Optional[str] = None
    action_data: Optional[dict] = None
    success: bool = True
