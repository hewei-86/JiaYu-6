from datetime import timedelta
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import alipay_sandbox
from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..membership_service import (
    MEMBERSHIP_DAYS, MEMBERSHIP_PRICE_CENTS, MEMBERSHIP_TRYONS, active_order, lock_account, utcnow,
)
from ..models import MembershipOrder, MembershipSandboxTrade, User
from ..serializers import iso

router = APIRouter(prefix=f"{settings.api_prefix}/membership", tags=["membership"])


ORDER_TTL = timedelta(minutes=30)


def order_view(order: MembershipOrder, trade: MembershipSandboxTrade | None = None) -> dict:
    now = utcnow()
    expired = not trade and not order.paid_at and order.created_at + ORDER_TTL <= now
    lifecycle = ("expired" if order.expires_at and order.expires_at <= now else "active") if order.paid_at else (
        "closed" if expired or trade and trade.closed_at else "awaiting_payment")
    return {
        "id": order.id,
        "lifecycle": lifecycle,
        "status": "paid" if order.paid_at else "closed" if lifecycle == "closed" else "pending",
        "price_cents": order.price_cents,
        "created_at": iso(order.created_at),
        "paid_at": iso(order.paid_at),
        "expires_at": iso(order.expires_at),
        "payment_method": "alipay_sandbox" if trade else "simulation",
    }


@router.get("/me")
def get_membership(current: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    order = active_order(db, current.id, utcnow())
    orders = []
    sandbox = settings.sandbox_payment_available(current.id)
    if sandbox or settings.membership_simulation_enabled:
        orders = [
            order_view(item, trade) for item, trade in db.execute(
                select(MembershipOrder, MembershipSandboxTrade).outerjoin(MembershipSandboxTrade)
                .where(MembershipOrder.user_id == current.id)
                .order_by(MembershipOrder.created_at.desc()).limit(15)
            )
        ]
    member_remaining = order.remaining_tryons if order else 0
    return {
        "plan": {"price_cents": MEMBERSHIP_PRICE_CENTS, "duration_days": MEMBERSHIP_DAYS, "tryons": MEMBERSHIP_TRYONS},
        "active": order is not None,
        "expires_at": iso(order.expires_at) if order else None,
        "free_remaining": current.generation_quota,
        "member_remaining": member_remaining,
        "remaining_quota": current.generation_quota + member_remaining,
        "simulation_enabled": settings.membership_simulation_enabled,
        "alipay_sandbox_enabled": sandbox,
        "orders": orders,
    }


def require_simulation() -> None:
    if not settings.membership_simulation_enabled:
        raise HTTPException(404, detail="本环境未开放会员购买")


@router.post("/orders")
def create_order(current: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    sandbox = settings.sandbox_payment_available(current.id)
    if not sandbox:
        require_simulation()
    lock_account(db, current.id)
    now = utcnow()
    if active_order(db, current.id, now, lock=True):
        raise HTTPException(409, detail="会员有效期内暂不能重复购买")
    query = (
        select(MembershipOrder, MembershipSandboxTrade).outerjoin(MembershipSandboxTrade)
        .where(MembershipOrder.user_id == current.id, MembershipOrder.paid_at.is_(None))
        .order_by(MembershipOrder.created_at.desc()).limit(1).with_for_update()
    )
    criterion = MembershipSandboxTrade.order_id.is_not(None) if sandbox else MembershipSandboxTrade.order_id.is_(None)
    if not sandbox:
        query = query.where(MembershipOrder.created_at > now - ORDER_TTL)
    existing = db.execute(query.where(criterion, MembershipSandboxTrade.closed_at.is_(None))).first()
    order, trade = existing if existing else (None, None)
    if order is None:
        order = MembershipOrder(
            id=uuid4().hex, user_id=current.id,
            price_cents=MEMBERSHIP_PRICE_CENTS, duration_days=MEMBERSHIP_DAYS,
            tryon_allowance=MEMBERSHIP_TRYONS, created_at=now,
        )
        db.add(order)
        if sandbox:
            db.flush()
            trade = MembershipSandboxTrade(order_id=order.id)
            db.add(trade)
    db.commit()
    return order_view(order, trade)


@router.post("/orders/{order_id}/simulate-payment")
def simulate_payment(
    order_id: str, current: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> dict:
    require_simulation()
    lock_account(db, current.id)
    order = db.scalar(
        select(MembershipOrder)
        .where(MembershipOrder.id == order_id, MembershipOrder.user_id == current.id).with_for_update()
    )
    if order is None or db.get(MembershipSandboxTrade, order_id):
        raise HTTPException(404, detail="会员订单不存在")
    if order.paid_at is None:
        now = utcnow()
        if order.created_at + ORDER_TTL <= now:
            raise HTTPException(409, "模拟订单已过期，请重新下单")
        if active_order(db, current.id, now, lock=True):
            raise HTTPException(409, detail="会员有效期内暂不能重复购买")
        order.paid_at = now
        order.expires_at = now + timedelta(days=order.duration_days)
        order.remaining_tryons = order.tryon_allowance
    db.commit()
    return order_view(order)


def _sandbox_order(db: Session, user_id: int, order_id: str):
    if not settings.sandbox_payment_available(user_id):
        raise HTTPException(404, "当前账号未开放支付宝沙箱支付")
    row = db.execute(
        select(MembershipOrder, MembershipSandboxTrade).join(MembershipSandboxTrade)
        .where(MembershipOrder.id == order_id, MembershipOrder.user_id == user_id)
    ).first()
    if row is None:
        raise HTTPException(404, "支付宝沙箱订单不存在")
    return row


@router.post("/orders/{order_id}/alipay-checkout")
def alipay_checkout(order_id: str, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order, trade = _sandbox_order(db, current.id, order_id)
    if order.paid_at or trade.closed_at:
        raise HTTPException(409, "订单已完成或关闭，请刷新订单状态")
    try:
        return {"checkout_url": alipay_sandbox.checkout_url(order.id, order.price_cents)}
    except alipay_sandbox.SandboxError as exc:
        raise HTTPException(503, str(exc)) from None


def apply_sandbox_payment(db: Session, payload: dict, *, notification: bool, expected_order_id: str | None = None):
    order_id = payload.get("out_trade_no")
    if not isinstance(order_id, str) or len(order_id) != 32 or (expected_order_id and expected_order_id != order_id):
        raise HTTPException(409, "支付宝订单号不匹配")
    if (notification or "app_id" in payload) and payload.get("app_id") != settings.alipay_app_id:
        raise HTTPException(409, "支付宝应用不匹配")
    if (notification or "seller_id" in payload) and payload.get("seller_id") != settings.alipay_seller_id:
        raise HTTPException(409, "支付宝收款方不匹配")
    user_id = db.scalar(select(MembershipOrder.user_id).where(MembershipOrder.id == order_id))
    if user_id is None or not settings.sandbox_payment_available(user_id):
        raise HTTPException(404, "支付宝沙箱订单不存在")
    lock_account(db, user_id)
    row = db.execute(
        select(MembershipOrder, MembershipSandboxTrade).join(MembershipSandboxTrade)
        .where(MembershipOrder.id == order_id).with_for_update().execution_options(populate_existing=True)
    ).first()
    if row is None:
        raise HTTPException(404, "支付宝沙箱订单不存在")
    order, trade = row
    try:
        amount = Decimal(str(payload.get("total_amount")))
        if not amount.is_finite() or amount != Decimal(order.price_cents) / 100:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise HTTPException(409, "支付宝支付金额不匹配") from None
    payment_status = payload.get("trade_status")
    if payment_status not in {"TRADE_SUCCESS", "TRADE_FINISHED", "WAIT_BUYER_PAY", "TRADE_CLOSED"}:
        raise HTTPException(409, "未知的支付宝交易状态")
    if payment_status in {"TRADE_SUCCESS", "TRADE_FINISHED"}:
        trade_no = payload.get("trade_no")
        if not isinstance(trade_no, str) or not 1 <= len(trade_no) <= 64 or (trade.trade_no and trade.trade_no != trade_no):
            raise HTTPException(409, "支付宝交易号不匹配")
        if not order.paid_at:
            if trade.closed_at:
                raise HTTPException(409, "沙箱订单已关闭")
            now = utcnow()
            current = active_order(db, user_id, now, lock=True)
            expires_from = current.expires_at if current else now
            order.paid_at = now
            order.expires_at = expires_from + timedelta(days=order.duration_days)
            order.remaining_tryons = order.tryon_allowance
            trade.trade_no = trade_no
    elif payment_status == "TRADE_CLOSED" and not order.paid_at and not trade.closed_at:
        trade.closed_at = utcnow()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "支付宝交易号已关联其他订单") from None
    return order


@router.post("/orders/{order_id}/alipay-query")
def query_alipay_payment(order_id: str, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order, trade = _sandbox_order(db, current.id, order_id)
    return reconcile_order(db, order, trade)


def reconcile_order(db, order, trade, *, audit=None):
    order_id = order.id
    if order.paid_at or trade.closed_at:
        return order_view(order, trade)
    db.rollback()
    try:
        payload = alipay_sandbox.query_trade(order_id)
    except alipay_sandbox.SandboxError as exc:
        raise HTTPException(502, str(exc)) from None
    if audit:
        audit()
    if payload:
        order = apply_sandbox_payment(db, payload, notification=False, expected_order_id=order_id)
        trade = db.get(MembershipSandboxTrade, order_id)
    else:
        db.commit()
        db.refresh(order)
        db.refresh(trade)
    return order_view(order, trade)


@router.post("/alipay/notify", response_class=PlainTextResponse)
async def alipay_notify(request: Request, db: Session = Depends(get_db)):
    try:
        form = await request.form()
        pairs = form.multi_items()
        if len(pairs) != len(form) or any(not isinstance(value, str) for _, value in pairs):
            return "failure"
        payload = dict(pairs)
        if not alipay_sandbox.verified_notification(payload):
            return "failure"
        apply_sandbox_payment(db, payload, notification=True)
    except (alipay_sandbox.SandboxError, HTTPException, ValueError):
        db.rollback()
        return "failure"
    return "success"
