from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import delete
from ..salon_models import SalonQuote
from sqlalchemy.exc import IntegrityError
from ..salon_models import SalonReservedTime
from ..repositories.booking import _access, _latest_quote
from .transaction import transaction

LOCAL_TIME = timezone(timedelta(hours=8))


def _future(when: datetime) -> bool:
    return when > datetime.now(LOCAL_TIME).replace(tzinfo=None)


def confirm(db, current, item_id, payload):
    try:
        with transaction(db):
            item, merchant = _access(db, item_id, current, role="customer", lock=True)
            quote = _latest_quote(db, item.id, lock=True)
            if item.status == "confirmed" and quote and quote.id == payload.quote_id:
                return item
            if merchant.status != "approved" or item.status != "quoted" or not quote or quote.id != payload.quote_id:
                raise HTTPException(409, "报价已变化，请刷新查看")
            if not _future(quote.start_at):
                raise HTTPException(409, "这份报价的到店时间已过")
            reserve(db, item, quote)
            item.status = "confirmed"
    except IntegrityError as exc:
        raise HTTPException(409, "这个时段已被预约，请商家重新报价") from exc
    return item


def reserve(db, item, quote):
    db.add_all([
        SalonReservedTime(merchant_id=item.merchant_id, consultation_id=item.id,
                          start_at=quote.start_at + timedelta(minutes=offset))
        for offset in range(0, quote.duration, 15)
    ])


# Merchant actions never trust a client-supplied role.
STEPS = {
    "wait": ({"confirmed"}, "waiting"),
    "start": ({"waiting"}, "servicing"),
    "finish": ({"servicing"}, "completed"),
    "no_show": ({"waiting"}, "no_show"),
    "cancel": ({"confirmed", "waiting"}, None),
    "reschedule": ({"confirmed", "waiting"}, "confirmed"),
}


def transition(db, current, item_id, payload):
    action = payload.action
    role = None if action == "cancel" else "customer" if action == "reschedule" else "merchant"
    try:
        with transaction(db):
            item, merchant = _access(db, item_id, current, role=role, lock=True)
            quote = _latest_quote(db, item_id, lock=True)
            allowed, target = STEPS[action]
            if item.status not in allowed or not quote or quote.id != payload.quote_id:
                raise HTTPException(409, "预约状态或时间已更新，请刷新")
            if merchant.status != "approved" and action not in {"cancel", "finish"}:
                raise HTTPException(409, "商家当前不可接单")
            if action == "no_show" and _future(quote.start_at):
                raise HTTPException(409, "到店时间未到")
            if action == "cancel":
                target = "customer_cancelled" if current.id == item.customer_id else "merchant_cancelled"
            if action in {"cancel", "finish", "no_show", "reschedule"}:
                db.execute(delete(SalonReservedTime).where(SalonReservedTime.consultation_id == item_id))
            if action == "reschedule":
                start = payload.start_at
                if (not _future(quote.start_at) or not _future(start) or start == quote.start_at
                        or start > datetime.now(LOCAL_TIME).replace(tzinfo=None) + timedelta(days=365)):
                    raise HTTPException(409, "请在原预约开始前选择一年内的其他未来时段")
                new = SalonQuote(consultation_id=item_id, start_at=start, duration=quote.duration,
                                 price_min=quote.price_min, price_max=quote.price_max, note=quote.note)
                db.add(new)
                reserve(db, item, new)
            item.status = target
            if action in {"cancel", "no_show"}:
                item.close_reason = payload.reason
    except IntegrityError as exc:
        raise HTTPException(409, "新时段已被占用，原预约保持不变") from exc
    return item
