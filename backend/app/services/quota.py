from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..models import TryonRequestKey
from ..membership_service import adjust_free_quota, charge_tryon_quota, remaining_tryons, lock_account
from ..serializers import user_public
from ..repositories.accounts import _audit, find_user, _submitted_job
from .transaction import transaction


def update_user(db: Session, user_id, payload, request, admin):
    with transaction(db):
        user = find_user(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        adjustment = payload.generation_quota is not None
        balance = adjust_free_quota(db, user, payload) if adjustment else user.generation_quota
        before = {"status": user.status, "generation_quota": balance}
        if payload.status is not None:
            user.status = payload.status
        _audit(
            db,
            admin,
            request,
            "user.update",
            "user",
            user.id,
            before=before,
            after={"status": user.status, "generation_quota": user.generation_quota,
                   **({"operation": payload.operation, "reason": payload.reason.strip()} if adjustment else {})},
        )
        return {"ok": True, "user": {**user_public(user), "status": user.status, "generation_quota": user.generation_quota}}


def submit(db, current, job, key):
    with transaction(db):
        if key:
            lock_account(db, current.id)
            existing = _submitted_job(db, current.id, key, locked=True)
            if existing:
                db.refresh(current, with_for_update=True)
                return existing, remaining_tryons(db, current), False
        balance = charge_tryon_quota(db, current, job)
        if key:
            db.add(TryonRequestKey(user_id=current.id, request_key=key, job_id=job.id))
        return job, balance, True
