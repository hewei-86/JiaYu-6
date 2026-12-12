from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..models import Look, Post
from ..repositories import posts
from .transaction import transaction


def publish(db: Session, current, payload):
    with transaction(db):
        if payload.look_id:
            look = posts.lock_look(db, payload.look_id)
            if not look or look.status == "deleted" or look.user_id != current.id:
                raise HTTPException(status_code=404, detail="款式不存在")
        else:
            look = Look(
                user_id=current.id,
                name=payload.name,
                subtitle=payload.subtitle,
                shape=payload.shape,
                nails=payload.nails or {},
                status="published",
                source="user",
            )
            db.add(look)
            db.flush()
        look.status = "published"
        images = [url for url in (payload.images or []) if isinstance(url, str) and url.strip()][:9]
        post = Post(
            user_id=current.id,
            look_id=look.id,
            title=payload.title.strip(),
            caption=payload.caption.strip(),
            tags=payload.tags[:8],
            cover_url=images[0] if images else None,
            images=images,
            status="published",
            visibility="public",
            embedding_status="pending",
        )
        posts.stage_publication(db, post)
        return post
