from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .config import settings
from .models import MembershipOrder, MembershipSandboxTrade, TryonDiagnostics, TryonJob, TryonMembershipCharge, User

MEMBERSHIP_PRICE_CENTS = 1290
MEMBERSHIP_DAYS = 30
MEMBERSHIP_TRYONS = 20


def utcnow() -> datetime:
    from .clock import db_now
    return db_now()


def lock_account(db: Session, user_id: int) -> None:
    # Serialize writes for one account in MySQL, and acquire a write lock in SQLite.
    db.execute(
        update(User)
        .where(User.id == user_id)
        .values(generation_quota=User.generation_quota, updated_at=User.updated_at)
        .execution_options(synchronize_session=False)
    )


def active_order(db: Session, user_id: int, now: datetime, *, lock: bool = False) -> MembershipOrder | None:
    sandbox = settings.sandbox_payment_available(user_id)
    if not sandbox and not settings.membership_simulation_enabled:
        return None
    sandbox_order = select(MembershipSandboxTrade.order_id).where(MembershipSandboxTrade.order_id == MembershipOrder.id).exists()
    query = (
        select(MembershipOrder)
        .where(MembershipOrder.user_id == user_id, MembershipOrder.expires_at > now, sandbox_order if sandbox else ~sandbox_order)
        .order_by(MembershipOrder.expires_at.desc())
        .limit(1)
    )
    if lock:
        query = query.with_for_update()
    return db.scalar(query)


def remaining_tryons(db: Session, user: User) -> int:
    order = active_order(db, user.id, utcnow())
    return user.generation_quota + (order.remaining_tryons if order else 0)


def charge_tryon_quota(db: Session, user: User, job: TryonJob) -> int:
    lock_account(db, user.id)
    db.refresh(user, with_for_update=True)
    order = active_order(db, user.id, utcnow(), lock=True)
    if order and order.remaining_tryons > 0:
        order.remaining_tryons -= 1
        source = "membership"
    else:
        if user.generation_quota <= 0:
            raise HTTPException(429, detail="AI 试戴次数已用完，可前往会员中心")
        user.generation_quota -= 1
        source = "free"
    job.quota_charged = True
    db.add(job)
    db.flush()
    if source == "membership":
        db.add(TryonMembershipCharge(job_id=job.id, order_id=order.id))
    db.add(TryonDiagnostics(job_id=job.id, quota_source=source))
    return user.generation_quota + (order.remaining_tryons if order else 0)


def refund_tryon_quota(db: Session, job: TryonJob) -> None:
    lock_account(db, job.user_id)
    result = db.execute(
        update(TryonJob)
        .where(TryonJob.id == job.id, TryonJob.quota_charged.is_(True))
        .values(quota_charged=False)
    )
    if result.rowcount != 1:
        return
    charge = db.get(TryonMembershipCharge, job.id)
    diagnostics = db.get(TryonDiagnostics, job.id)
    if diagnostics is None:
        diagnostics = TryonDiagnostics(job_id=job.id)
        db.add(diagnostics)
    diagnostics.quota_source = "membership" if charge else "free"
    diagnostics.refunded_at = utcnow()
    if charge:
        db.execute(
            update(MembershipOrder)
            .where(MembershipOrder.id == charge.order_id)
            .values(remaining_tryons=MembershipOrder.remaining_tryons + 1)
        )
    else:
        db.execute(update(User).where(User.id == job.user_id).values(generation_quota=User.generation_quota + 1))


def adjust_free_quota(db, user, payload):
    lock_account(db, user.id)
    db.refresh(user, with_for_update=True)
    before = user.generation_quota
    if payload.operation == 'set':
        if payload.expected_quota != before:
            raise HTTPException(409, '余额已变化，请刷新后重试')
        target = payload.generation_quota
    else:
        target = before + (1 if payload.operation == 'add' else -1) * payload.generation_quota
    if not 0 <= target <= 1000:
        raise HTTPException(422, '调整后余额必须在 0 至 1000 之间')
    user.generation_quota = target
    return before
