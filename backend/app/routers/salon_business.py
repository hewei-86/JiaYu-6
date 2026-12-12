import re
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import get_current_admin, get_current_user
from ..models import AdminUser, AuditLog, Post, User
from ..salon_models import Consultation, Merchant, SalonQuote, SalonReservedTime
from ..serializers import iso
from .admin import _audit

from ..repositories.booking import _access, _latest_quote
from ..services import booking
from ..services.booking import _future, LOCAL_TIME

router = APIRouter(prefix=settings.api_prefix, tags=["salon-business"])
Db = Annotated[Session, Depends(get_db)]
Customer = Annotated[User, Depends(get_current_user)]
Admin = Annotated[AdminUser, Depends(get_current_admin)]
# The first rollout serves merchants in mainland China.



class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class MerchantInput(Input):
    name: str = Field(min_length=2, max_length=80)
    kind: Literal["independent", "store"]
    area: str = Field(min_length=2, max_length=100)
    specialties: str = Field(default="", max_length=200)
    price_note: str = Field(default="", max_length=80)
    portfolio_url: str = Field(default="", max_length=500)
    poi_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,64}$")

    @field_validator("portfolio_url")
    @classmethod
    def valid_portfolio(cls, value):
        if value:
            url = urlsplit(value)
            base = urlsplit(settings.public_base_url)
            local = (url.scheme, url.netloc) == (base.scheme, base.netloc) and url.path.startswith("/media/posts/")
            if (url.scheme != "https" and not local) or not url.hostname or url.username or url.password:
                raise ValueError("作品链接必须使用 HTTPS")
        return value


class ReviewInput(Input):
    status: Literal["approved", "rejected", "disabled"]
    note: str = Field(default="", max_length=200)


class ConsultationInput(Input):
    request_key: str = Field(pattern=r"^[a-zA-Z0-9_-]{16,64}$")
    merchant_id: int = Field(gt=0)
    post_id: int | None = Field(default=None, gt=0)
    preferred_date: date | None = None
    budget: int | None = Field(default=None, ge=1, le=100000)
    removal: bool = False
    notes: str = Field(default="", max_length=500)


class QuoteInput(Input):
    price_min: int = Field(ge=0, le=100000)
    price_max: int = Field(ge=0, le=100000)
    start_at: datetime
    duration: int = Field(ge=15, le=480, multiple_of=15)
    note: str = Field(default="", max_length=240)

    @model_validator(mode="after")
    def validate_quote(self):
        if self.price_max < self.price_min:
            raise ValueError("报价上限不能低于下限")
        if self.start_at.tzinfo is not None:
            self.start_at = self.start_at.astimezone(LOCAL_TIME).replace(tzinfo=None)
        if self.start_at.minute % 15 or self.start_at.second or self.start_at.microsecond:
            raise ValueError("到店时间需按 15 分钟选择")
        return self


class ConfirmInput(Input):
    quote_id: int = Field(gt=0)


class CloseInput(Input):
    reason: str = Field(default="", max_length=200)




def _merchant_view(merchant: Merchant, *, review=False) -> dict:
    value = {name: getattr(merchant, name) for name in (
        "id", "name", "kind", "area", "specialties", "portfolio_url", "price_note", "poi_id"
    )}
    if review:
        value.update(status=merchant.status, review_note=merchant.review_note, owner_id=merchant.owner_id)
    return value


def _owned_merchant(db: Session, user_id: int, *, lock=False) -> Merchant | None:
    query = select(Merchant).where(Merchant.owner_id == user_id)
    return db.scalar(query.with_for_update() if lock else query)


def _post(db: Session, post_id: int | None) -> Post | None:
    if post_id:
        return db.scalar(select(Post).where(Post.id == post_id, Post.status == "published", Post.visibility == "public"))
    return None




def _consultation_view(db: Session, item: Consultation, current: User, batch=None) -> dict:
    if batch is None:
        merchant = db.get(Merchant, item.merchant_id)
        post = _post(db, item.post_id)
        quote = _latest_quote(db, item.id)
    else:
        merchants, posts, quotes = batch
        merchant, post, quote = merchants[item.merchant_id], posts.get(item.post_id), quotes.get(item.id)
    return {
        "id": item.id, "merchant": _merchant_view(merchant), "status": item.status,
        "as_merchant": merchant.owner_id == current.id, "merchant_active": merchant.status == "approved",
        "reference_title": item.reference_title,
        "reference_image": (post.cover_url or next(iter(post.images or []), None)) if post else None,
        "preferred_date": item.preferred_date, "budget": item.budget, "removal": item.removal,
        "notes": item.notes, "close_reason": item.close_reason, "created_at": (item.created_at + timedelta(hours=8)).replace(tzinfo=LOCAL_TIME),
        "quote": None if not quote else {
            "id": quote.id, "price_min": quote.price_min, "price_max": quote.price_max,
            "start_at": quote.start_at.replace(tzinfo=LOCAL_TIME), "duration": quote.duration, "note": quote.note, "expired": not _future(quote.start_at),
        },
    }




@router.get("/salon-business/application")
def get_application(current: Customer, db: Db):
    merchant = _owned_merchant(db, current.id)
    return _merchant_view(merchant, review=True) if merchant else None


@router.put("/salon-business/application")
def submit_application(payload: MerchantInput, current: Customer, db: Db):
    if payload.portfolio_url:
        url = urlsplit(payload.portfolio_url)
        base = urlsplit(settings.public_base_url)
        if (url.scheme, url.netloc) == (base.scheme, base.netloc) and not re.fullmatch(
            rf"/media/posts/{current.id}/[a-f0-9]{{32}}\.(?:jpg|jpeg|png|webp)", url.path,
        ):
            raise HTTPException(422, "请上传本人拥有的作品照片")
    merchant = _owned_merchant(db, current.id, lock=True)
    if merchant and merchant.status in {"approved", "disabled"}:
        raise HTTPException(409, "已通过或停用的商家资料请联系平台处理")
    if not merchant:
        merchant = Merchant(owner_id=current.id)
        db.add(merchant)
    for name, value in payload.model_dump().items():
        setattr(merchant, name, value)
    merchant.status = "pending"
    merchant.review_note = ""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "已有申请或该地点已被认领，请联系平台核对") from exc
    return _merchant_view(merchant, review=True)


@router.get("/admin/salon-merchants")
def list_applications(
    admin: Admin, db: Db,
    status: Literal["pending", "approved", "rejected", "disabled"] | None = None,
    q: Annotated[str, Query(max_length=100)] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(Merchant)
    if status:
        query = query.where(Merchant.status == status)
    if term := q.strip():
        query = query.where(or_(Merchant.name.contains(term, autoescape=True), Merchant.area.contains(term, autoescape=True)))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    order = Merchant.id.asc() if status == "pending" else Merchant.id.desc()
    rows = db.scalars(query.order_by(Merchant.status != "pending", order).offset(offset).limit(limit))
    return {"merchants": [_merchant_view(row, review=True) for row in rows], "total": total}


@router.get("/admin/salon-merchants/{merchant_id}")
def application_detail(merchant_id: int, admin: Admin, db: Db):
    merchant = db.get(Merchant, merchant_id)
    if not merchant:
        raise HTTPException(404, "商家不存在")
    history = db.execute(
        select(AuditLog, AdminUser.display_name)
        .outerjoin(AdminUser, AdminUser.id == AuditLog.admin_id)
        .where(AuditLog.target_type == "salon_merchant", AuditLog.target_id == str(merchant_id),
               AuditLog.action == "salon_merchant.review")
        .order_by(AuditLog.id.desc()).limit(30)
    )
    return {"merchant": _merchant_view(merchant, review=True), "history": [
        {
            "id": entry.id, "admin_name": display_name, "created_at": iso(entry.created_at),
            "status": (entry.after_json or {}).get("status"), "note": (entry.after_json or {}).get("review_note"),
        }
        for entry, display_name in history
    ]}


@router.post("/admin/salon-merchants/{merchant_id}/review")
def review_merchant(merchant_id: int, payload: ReviewInput, admin: Admin, db: Db, request: Request):
    merchant = db.scalar(select(Merchant).where(Merchant.id == merchant_id).with_for_update())
    if not merchant:
        raise HTTPException(404, "商家不存在")
    allowed = {"pending": {"approved", "rejected"}, "approved": {"disabled"}, "disabled": {"approved"}}
    if payload.status not in allowed.get(merchant.status, set()):
        raise HTTPException(409, "申请状态已变化，请刷新")
    before = {"status": merchant.status, "poi_id": merchant.poi_id}
    merchant.status = payload.status
    merchant.review_note = payload.note
    if payload.status == "rejected":
        merchant.poi_id = None
    _audit(db, admin, request, "salon_merchant.review", "salon_merchant", merchant.id, before, {
        "status": merchant.status, "poi_id": merchant.poi_id, "review_note": merchant.review_note,
    })
    db.commit()
    return _merchant_view(merchant, review=True)


@router.get("/salon-business/merchants")
def list_merchants(db: Db):
    query = select(Merchant).where(Merchant.status == "approved").order_by(Merchant.id.desc()).limit(100)
    return [_merchant_view(row) for row in db.scalars(query)]


@router.post("/salon-business/consultations", status_code=201)
def create_consultation(payload: ConsultationInput, current: Customer, db: Db):
    duplicate = select(Consultation).where(
        Consultation.customer_id == current.id, Consultation.request_key == payload.request_key,
    )
    if existing := db.scalar(duplicate):
        return _consultation_view(db, existing, current)
    merchant = db.get(Merchant, payload.merchant_id, with_for_update=True)
    if not merchant or merchant.status != "approved":
        raise HTTPException(404, "该商家暂未开放咨询")
    if merchant.owner_id == current.id:
        raise HTTPException(422, "请选择其他商家")
    post = _post(db, payload.post_id)
    if payload.post_id and not post:
        raise HTTPException(404, "帖子暂不可用于咨询")
    if not post and not payload.notes:
        raise HTTPException(422, "请填写想做的款式或服务需求")
    if payload.preferred_date and payload.preferred_date < datetime.now(LOCAL_TIME).date():
        raise HTTPException(422, "期望日期不能早于今天")
    item = Consultation(customer_id=current.id, reference_title=post.title if post else "", **payload.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        item = db.scalar(duplicate)
        if not item:
            raise
    return _consultation_view(db, item, current)


@router.get("/salon-business/consultations")
def list_consultations(current: Customer, db: Db, side: Literal["customer", "merchant"] = "customer",
                       offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1,le=100)] = 20):
    if side == "merchant":
        merchant = _owned_merchant(db, current.id)
        if not merchant:
            raise HTTPException(403, "尚未创建商家档案")
        scope = Consultation.merchant_id == merchant.id
    else:
        scope = Consultation.customer_id == current.id
    query = select(Consultation).where(scope).order_by(
        (Consultation.status != "pending"), Consultation.id.desc(),
    ).offset(offset).limit(limit)
    rows = db.scalars(query).all()
    if not rows:
        return []
    merchants = {m.id:m for m in db.scalars(select(Merchant).where(Merchant.id.in_({r.merchant_id for r in rows})))}
    posts = {p.id:p for p in db.scalars(select(Post).where(Post.id.in_({r.post_id for r in rows if r.post_id}),
                                                        Post.status=='published', Post.visibility=='public'))}
    latest = select(func.max(SalonQuote.id)).where(SalonQuote.consultation_id.in_([r.id for r in rows])).group_by(SalonQuote.consultation_id)
    quotes = {q.consultation_id:q for q in db.scalars(select(SalonQuote).where(SalonQuote.id.in_(latest)))}
    return [_consultation_view(db, row, current, (merchants,posts,quotes)) for row in rows]


@router.get("/salon-business/consultations/{item_id}")
def consultation_detail(item_id: int, current: Customer, db: Db):
    item, _ = _access(db, item_id, current)
    return _consultation_view(db, item, current)


@router.post("/salon-business/consultations/{item_id}/quote")
def submit_quote(item_id: int, payload: QuoteInput, current: Customer, db: Db):
    item, merchant = _access(db, item_id, current, role="merchant", lock=True)
    if merchant.status != "approved" or item.status not in {"pending", "quoted"}:
        raise HTTPException(409, "当前咨询无法报价")
    if not _future(payload.start_at):
        raise HTTPException(422, "请选择未来的到店时间")
    if payload.start_at > datetime.now(LOCAL_TIME).replace(tzinfo=None) + timedelta(days=365):
        raise HTTPException(422, "请选择一年内的到店时间")
    db.add(SalonQuote(consultation_id=item.id, **payload.model_dump()))
    item.status = "quoted"
    db.commit()
    return _consultation_view(db, item, current)


@router.post("/salon-business/consultations/{item_id}/confirm")
def confirm_quote(item_id: int, payload: ConfirmInput, current: Customer, db: Db):
    item = booking.confirm(db, current, item_id, payload)
    return _consultation_view(db, item, current)


@router.post("/salon-business/consultations/{item_id}/close")
def close_consultation(item_id: int, payload: CloseInput, current: Customer, db: Db):
    item, _ = _access(db, item_id, current, lock=True)
    if item.status not in {"pending", "quoted"}:
        raise HTTPException(409, "当前咨询无法关闭")
    item.status = "closed"
    item.close_reason = payload.reason
    db.commit()
    return _consultation_view(db, item, current)


class TransitionInput(ConfirmInput):
    action: Literal["wait", "start", "finish", "cancel", "reschedule", "no_show"]
    reason: str = Field(default="", max_length=200)
    start_at: datetime | None = None

    @model_validator(mode="after")
    def validate_slot(self):
        if (self.action == "reschedule") != (self.start_at is not None):
            raise ValueError("仅改期时必须填写新到店时间")
        if self.start_at:
            if self.start_at.tzinfo:
                self.start_at = self.start_at.astimezone(LOCAL_TIME).replace(tzinfo=None)
            if self.start_at.minute % 15 or self.start_at.second or self.start_at.microsecond:
                raise ValueError("到店时间需按 15 分钟选择")
        return self


@router.post("/salon-business/consultations/{item_id}/transition")
def change_booking(item_id: int, payload: TransitionInput, current: Customer, db: Db):
    item = booking.transition(db, current, item_id, payload)
    return _consultation_view(db, item, current)
