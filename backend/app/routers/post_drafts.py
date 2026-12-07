from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..community_index import sync_posts
from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..models import Look, Post, PostDraft, User
from ..schemas import PostDraftRequest
from ..serializers import iso, look_public
from .user import _post_payload

router = APIRouter(prefix=settings.api_prefix, tags=["post-drafts"])

DRAFT_LIMIT = 30
MAX_IMAGES = 9


def _normalize_images(images: list[str] | None) -> list[str]:
    cleaned = [item.strip() for item in (images or []) if isinstance(item, str) and item.strip()]
    return cleaned[:MAX_IMAGES]


def _draft_public(db: Session, draft: PostDraft) -> dict:
    images = _normalize_images(draft.images)
    look = db.get(Look, draft.look_id) if draft.look_id else None
    return {
        "id": draft.id,
        "title": draft.title or "",
        "caption": draft.caption or "",
        "tags": draft.tags or [],
        "images": images,
        "image_count": len(images),
        "cover_url": images[0] if images else None,
        "look_id": draft.look_id,
        "ai_job_id": draft.ai_job_id,
        "source": draft.source,
        "look": look_public(look) if look else None,
        "created_at": iso(draft.created_at),
        "updated_at": iso(draft.updated_at),
    }


def _owned_draft(db: Session, user: User, draft_id: int) -> PostDraft:
    draft = db.get(PostDraft, draft_id)
    if not draft or draft.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="草稿不存在")
    return draft


def _validate_look(db: Session, user: User, look_id: int | None) -> int | None:
    if not look_id:
        return None
    look = db.get(Look, look_id)
    if not look or look.user_id != user.id or look.status == "deleted":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="关联作品不存在")
    return look.id


def _apply(draft: PostDraft, payload: PostDraftRequest) -> None:
    draft.title = payload.title.strip()
    draft.caption = payload.caption.strip()
    draft.tags = [tag.strip() for tag in (payload.tags or []) if tag.strip()][:8]
    draft.images = _normalize_images(payload.images)
    draft.look_id = payload.look_id
    draft.source = payload.source
    draft.ai_job_id = payload.ai_job_id
    draft.updated_at = datetime.utcnow()


@router.get("/post-drafts")
def list_post_drafts(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(PostDraft)
        .filter(PostDraft.user_id == current.id)
        .order_by(PostDraft.updated_at.desc())
        .limit(DRAFT_LIMIT)
        .all()
    )
    return {
        "drafts": [_draft_public(db, draft) for draft in rows],
        "limit": DRAFT_LIMIT,
    }


@router.post("/post-drafts", status_code=status.HTTP_201_CREATED)
def create_post_draft(
    payload: PostDraftRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload.look_id = _validate_look(db, current, payload.look_id)

    # AI 结果反复点「存草稿」时复用同一条，避免刷出一堆同图草稿
    if payload.source == "ai-tryon" and payload.ai_job_id:
        existing = (
            db.query(PostDraft)
            .filter(PostDraft.user_id == current.id, PostDraft.ai_job_id == payload.ai_job_id)
            .first()
        )
        if existing:
            _apply(existing, payload)
            db.commit()
            db.refresh(existing)
            return {"draft": _draft_public(db, existing), "created": False}

    total = db.query(PostDraft).filter(PostDraft.user_id == current.id).count()
    if total >= DRAFT_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"草稿箱已满（最多 {DRAFT_LIMIT} 条），先清理一些再存吧",
        )

    draft = PostDraft(user_id=current.id)
    _apply(draft, payload)
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return {"draft": _draft_public(db, draft), "created": True}


@router.put("/post-drafts/{draft_id}")
def update_post_draft(
    draft_id: int,
    payload: PostDraftRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = _owned_draft(db, current, draft_id)
    payload.look_id = _validate_look(db, current, payload.look_id)
    _apply(draft, payload)
    db.commit()
    db.refresh(draft)
    return {"draft": _draft_public(db, draft)}


@router.delete("/post-drafts/{draft_id}")
def delete_post_draft(
    draft_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = _owned_draft(db, current, draft_id)
    db.delete(draft)
    db.commit()
    return {"ok": True, "draft_id": draft_id}


@router.post("/post-drafts/{draft_id}/publish", status_code=status.HTTP_201_CREATED)
def publish_post_draft(
    draft_id: int,
    background: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = _owned_draft(db, current, draft_id)
    images = _normalize_images(draft.images)
    title = (draft.title or "").strip() or "我的一套十指"

    look = db.get(Look, draft.look_id) if draft.look_id else None
    if not look or look.user_id != current.id or look.status == "deleted":
        look = Look(
            user_id=current.id,
            name=title[:80],
            subtitle="",
            shape="almond",
            nails={},
            cover_url=images[0] if images else None,
            status="published",
            source="user",
        )
        db.add(look)
        db.flush()
    else:
        look.status = "published"
        if not look.cover_url and images:
            look.cover_url = images[0]

    post = Post(
        user_id=current.id,
        look_id=look.id,
        title=title[:80],
        caption=(draft.caption or "").strip(),
        tags=[tag for tag in (draft.tags or []) if isinstance(tag, str)][:8],
        cover_url=images[0] if images else None,
        images=images,
        status="published",
        visibility="public",
        embedding_status="pending",
    )
    db.add(post)
    db.delete(draft)
    db.commit()
    db.refresh(post)
    background.add_task(sync_posts, post.id)
    return {"ok": True, "post": _post_payload(db, post, current), "draft_id": draft_id}
