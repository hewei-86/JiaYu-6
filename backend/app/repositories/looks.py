from sqlalchemy import update
from sqlalchemy.orm import Session
from fastapi import HTTPException
from ..models import Look, LookClientKey, Post
from ..community_index import public_works


def _look_from_client_key(db: Session, user_id: int, client_key: str) -> Look | None:
    key = db.get(LookClientKey, (user_id, client_key))
    look = db.get(Look, key.look_id) if key else None
    if look and look.status == "deleted":
        raise HTTPException(status_code=410, detail="作品已在其他设备删除")
    return look


def compare_and_swap(db, look_id, current, payload):
    changes = dict(name=payload.name, subtitle=payload.subtitle, shape=payload.shape, version=Look.version + 1)
    if payload.nails is not None:
        changes["nails"] = payload.nails
    changed = db.execute(update(Look).where(
        Look.id == look_id, Look.user_id == current.id, Look.status != "deleted",
        Look.version == payload.version,
    ).values(**changes).execution_options(synchronize_session=False))
    look = db.get(Look, look_id, with_for_update=True, populate_existing=True)
    return look, changed.rowcount


def linked_posts(db, look_id):
    return public_works(db).filter(Post.look_id == look_id).all()


def find(db, look_id):
    return db.get(Look, look_id)
