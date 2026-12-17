import enum
from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    expired = "expired"
    deleted = "deleted"


class BillingCycle(str, enum.Enum):
    monthly = "monthly"
    yearly = "yearly"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    alice_id = Column(String, unique=True, index=True, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    subscriptions = relationship(
        "Subscription", back_populates="owner", cascade="all, delete-orphan"
    )


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    service_name = Column(String, nullable=False)
    cost = Column(Float, nullable=False)
    currency = Column(String, default="RUB")
    billing_cycle = Column(Enum(BillingCycle), default=BillingCycle.monthly)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    status = Column(
        Enum(SubscriptionStatus), default=SubscriptionStatus.active, nullable=False
    )
    category = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    owner = relationship("User", back_populates="subscriptions")


class DialogState(Base):
    """Память диалога с Алисой: реплики и незаконченное действие."""

    __tablename__ = "dialog_states"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    history = Column(Text, nullable=False, default="[]")
    pending = Column(Text, nullable=True)
    focus_subscription_id = Column(Integer, nullable=True)
    focus_name = Column(String, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow)
