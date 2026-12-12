from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..salon_models import Merchant, Consultation, SalonQuote
from ..models import User


def _access(db: Session, item_id: int, current: User, *, role=None, lock=False):
    query = select(Consultation).where(Consultation.id == item_id)
    item = db.scalar(query.with_for_update() if lock else query)
    merchant_query = select(Merchant).where(Merchant.id == item.merchant_id) if item else None
    merchant = db.scalar(merchant_query.with_for_update() if lock else merchant_query) if item else None
    if not item or not merchant or not (
        (role != "merchant" and item.customer_id == current.id)
        or (role != "customer" and merchant.owner_id == current.id)
    ):
        raise HTTPException(404, "咨询不存在")
    return item, merchant


def _latest_quote(db: Session, consultation_id: int, *, lock=False) -> SalonQuote | None:
    query = select(SalonQuote).where(SalonQuote.consultation_id == consultation_id).order_by(SalonQuote.id.desc()).limit(1)
    return db.scalar(query.with_for_update() if lock else query)
