from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..models import Look, LookClientKey
from ..community_index import enqueue
from ..serializers import look_public
from ..repositories import looks
from ..repositories.looks import _look_from_client_key
from .transaction import transaction


def create_look(db: Session, current, payload):
    try:
        with transaction(db):
            if payload.client_key:
                existing = _look_from_client_key(db, current.id, payload.client_key)
                if existing:
                    return {**look_public(existing), "reused": True}
            look = Look(
                user_id=current.id,
                name=payload.name,
                subtitle=payload.subtitle,
                shape=payload.shape,
                nails=payload.nails or {},
                status="draft",
                source="user",
            )
            db.add(look)
            if payload.client_key:
                db.flush()
                db.add(LookClientKey(user_id=current.id, client_key=payload.client_key, look_id=look.id))
    except IntegrityError:
        if payload.client_key:
            existing = _look_from_client_key(db, current.id, payload.client_key)
            if existing:
                return {**look_public(existing), "reused": True}
        raise
    db.refresh(look)
    return look_public(look)


def update_look(db: Session, current, look_id, payload):
    with transaction(db):
        look, count = looks.compare_and_swap(db, look_id, current, payload)
        if not look or look.user_id != current.id or look.status == "deleted":
            raise HTTPException(404, "作品不存在")
        if count != 1:
            raise HTTPException(409, {"code":"look_conflict", "version":look.version, "id":look.id})
        posts = looks.linked_posts(db, look.id)
        for post, _ in posts:
            post.embedding_status, post.indexed_at = "pending", None
        db.flush()
        saved = look_public(look)
        enqueue(db, *(post.id for post, _ in posts))
        return saved


def delete_look(db: Session, current, look_id):
    with transaction(db):
        look = looks.find(db, look_id)
        if not look or look.user_id != current.id:
            raise HTTPException(status_code=404, detail="作品不存在")
        # 软删除：社区里已发布的帖子仍会保留，只是不再出现在「我的作品」
        look.status = "deleted"
        return {"ok": True, "look_id": look_id}
