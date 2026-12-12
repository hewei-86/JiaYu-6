from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base
from .models import utcnow


class Merchant(Base):
    __tablename__ = "salon_merchants"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20))
    area: Mapped[str] = mapped_column(String(100))
    specialties: Mapped[str] = mapped_column(String(200), default="")
    portfolio_url: Mapped[str] = mapped_column(String(500), default="")
    poi_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    price_note: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    review_note: Mapped[str] = mapped_column(String(200), default="")


class Consultation(Base):
    __tablename__ = "salon_consultations"
    __table_args__ = (UniqueConstraint("customer_id", "request_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("salon_merchants.id"), index=True)
    request_key: Mapped[str] = mapped_column(String(64))
    post_id: Mapped[int | None] = mapped_column(ForeignKey("posts.id", ondelete="SET NULL"))
    reference_title: Mapped[str] = mapped_column(String(160), default="")
    preferred_date: Mapped[date | None] = mapped_column(Date)
    budget: Mapped[int | None] = mapped_column(Integer)
    removal: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    close_reason: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class SalonQuote(Base):
    __tablename__ = "salon_quotes"

    id: Mapped[int] = mapped_column(primary_key=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("salon_consultations.id"), index=True)
    price_min: Mapped[int]
    price_max: Mapped[int]
    duration: Mapped[int]
    start_at: Mapped[datetime] = mapped_column(DateTime)
    note: Mapped[str] = mapped_column(String(240), default="")


class SalonReservedTime(Base):
    __tablename__ = "salon_reserved_times"

    merchant_id: Mapped[int] = mapped_column(ForeignKey("salon_merchants.id"), primary_key=True)
    start_at: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("salon_consultations.id"), index=True)

from sqlalchemy import Index
Index('ix_page_salon_quotes', SalonQuote.consultation_id, SalonQuote.id)
Index('ix_page_salon_consultations', Consultation.merchant_id, Consultation.status, Consultation.id)
