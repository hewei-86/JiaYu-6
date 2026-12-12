from fastapi import Request
from sqlalchemy.orm import Session
from sqlalchemy import select
from ..models import AuditLog, AdminUser, User, TryonJob, TryonRequestKey
from ..deps import client_meta


def find_user(db, user_id):
    return db.get(User, user_id)


def _audit(
    db: Session,
    admin: AdminUser,
    request: Request,
    action: str,
    target_type: str = "",
    target_id: str | int = "",
    before: dict | None = None,
    after: dict | None = None,
) -> None:
    ip, agent = client_meta(request)
    db.add(
        AuditLog(
            admin_id=admin.id,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
            before_json=before,
            after_json=after,
            ip=ip,
            user_agent=agent[:500],
        )
    )


def _submitted_job(db: Session, user_id: int, key: str, *, locked: bool = False) -> TryonJob | None:
    query = select(TryonJob).join(TryonRequestKey, TryonRequestKey.job_id == TryonJob.id).where(
        TryonRequestKey.user_id == user_id, TryonRequestKey.request_key == key,
    )
    return db.scalar(query.with_for_update() if locked else query)
