from __future__ import annotations
from app.clock import db_now

import hashlib
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..community_index import enqueue, wake_index
from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..membership_service import lock_account
from ..models import DraftClientKey, Look, Post, PostDraft, TryonJob, TryonPublication, User
from ..schemas import PostDraftRequest
from ..serializers import iso, look_public
from .user import _post_payload

router = APIRouter(prefix=settings.api_prefix, tags=["post-drafts"])

DRAFT_LIMIT = 30
MAX_IMAGES = 9


def _normalize_images(images: list[str] | None) -> list[str]:
    cleaned = [item.strip() for item in (images or []) if isinstance(item, str) and item.strip()]
    return cleaned[:MAX_IMAGES]


def _publish_key(draft: PostDraft) -> str:
    identity = f"{draft.id}:{draft.created_at.isoformat()}"
    return hashlib.sha256(identity.encode()).hexdigest()


class DraftPublishRequest(BaseModel):
    changes: PostDraftRequest | None = None
    ai_job_id: int | None = None
    request_key: str | None = Field(default=None, min_length=1, max_length=80)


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
        "publish_key": _publish_key(draft) if draft.ai_job_id else None,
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
    draft.updated_at = db_now()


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
    lock_account(db, current.id)
    payload.look_id = _validate_look(db, current, payload.look_id)
    if payload.client_key:
        entry = db.get(DraftClientKey, (current.id, payload.client_key), with_for_update=True)
        if entry:
            if entry.draft_id is None:
                raise HTTPException(410, "草稿已删除或已发布")
            existing = db.get(PostDraft, entry.draft_id, with_for_update=True)
            if not existing or existing.user_id != current.id:
                raise HTTPException(410, "草稿已删除或已发布")
            return {"draft": _draft_public(db, existing), "created": False}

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

    # MySQL 普通读取可能沿用鉴权查询的旧快照。用当前读校验该账号的上限。
    occupied = (db.query(PostDraft.id).filter_by(user_id=current.id)
                .order_by(PostDraft.id).limit(DRAFT_LIMIT).with_for_update().all())
    if len(occupied) >= DRAFT_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"草稿箱已满（最多 {DRAFT_LIMIT} 条），先清理一些再存吧",
        )

    draft = PostDraft(user_id=current.id)
    _apply(draft, payload)
    db.add(draft)
    if payload.client_key:
        db.flush()
        db.add(DraftClientKey(user_id=current.id, client_key=payload.client_key, draft_id=draft.id))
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
    _consume_draft(db, draft)
    db.commit()
    return {"ok": True, "draft_id": draft_id}


def _consume_draft(db: Session, draft: PostDraft) -> None:
    db.query(DraftClientKey).filter_by(draft_id=draft.id).update({"draft_id": None})
    db.delete(draft)


@router.post("/post-drafts/{draft_id}/publish", status_code=status.HTTP_201_CREATED)
def publish_post_draft(
    draft_id: int,
    background: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    payload: DraftPublishRequest | None = None,
):
    lock_account(db, current.id)
    draft = db.get(PostDraft, draft_id, with_for_update=True)
    receipt = None
    if payload and payload.request_key and payload.ai_job_id:
        receipt = db.get(TryonPublication, (current.id, payload.ai_job_id, "key:" + payload.request_key),
                         with_for_update=True)
        if receipt and receipt.draft_id != draft_id:
            raise HTTPException(409, "发布标识与草稿不匹配")
    elif draft is None:
        receipt = db.scalar(select(TryonPublication).where(
            TryonPublication.user_id == current.id, TryonPublication.draft_id == draft_id,
        ).order_by(TryonPublication.post_id.desc()).limit(1).with_for_update())
    if receipt:
        post_id = receipt.post_id
        db.commit()
        return {"ok": True, "post": _post_payload(db, db.get(Post, post_id), current), "draft_id": draft_id}
    if draft is None or draft.user_id != current.id:
        raise HTTPException(404, "草稿不存在")
    if payload and payload.ai_job_id and (
        draft.ai_job_id != payload.ai_job_id or payload.request_key != _publish_key(draft)
    ):
        raise HTTPException(409, "草稿已变更，请重新打开")
    if payload and payload.changes:
        if not payload.request_key or not payload.ai_job_id:
            raise HTTPException(400, "缺少草稿发布标识")
        changes = payload.changes
        changes.look_id = _validate_look(db, current, changes.look_id)
        changes.ai_job_id = draft.ai_job_id
        changes.source = draft.source
        _apply(draft, changes)
    if draft.ai_job_id:
        job = db.get(TryonJob, draft.ai_job_id)
        if not job or job.user_id != current.id:
            raise HTTPException(404, "生成任务不存在")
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
    if draft.ai_job_id:
        db.flush()
        db.add(TryonPublication(user_id=current.id, job_id=draft.ai_job_id, request_key="key:" + _publish_key(draft),
                                post_id=post.id, draft_id=draft_id))
    _consume_draft(db, draft)
    db.flush()
    enqueue(db,post.id)
    db.commit()
    background.add_task(wake_index.set)
    db.refresh(post)
    return {"ok": True, "post": _post_payload(db, post, current), "draft_id": draft_id}
