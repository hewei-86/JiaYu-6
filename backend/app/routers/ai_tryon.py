from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import uuid
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..ai_tryon_service import (
    _local_path,
    public_media_url,
    run_ai_tryon_job,
    save_input_image,
)
from ..community_index import sync_posts
from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..membership_service import charge_tryon_quota, lock_account, remaining_tryons
from ..models import Look, Post, PostDraft, TryonFeedback, TryonJob, TryonPublication, TryonRequestKey, User
from ..schemas import AiTryonCreateRequest, AiTryonPublishRequest, TryonDraftRequest
from ..serializers import iso, look_public, post_public
from ..tryon_design import render_design_reference
from .post_drafts import DRAFT_LIMIT, _draft_public

router = APIRouter(prefix="/api/v1/ai-tryon", tags=["ai-tryon"])


def _job_view(job: TryonJob) -> dict:
    title = (job.look_snapshot or {}).get("name")
    return {
        "id": job.id,
        "status": job.status,
        "provider": job.provider,
        "title": title[:80] if isinstance(title, str) and title.strip() else "AI 试戴",
        "error_message": job.error_message,
        "result_url": public_media_url(job.result_asset_url),
        "created_at": iso(job.created_at),
        "finished_at": iso(job.finished_at),
    }


def _owned_job(db: Session, user: User, job_id: int) -> TryonJob:
    job = db.get(TryonJob, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="生成任务不存在")
    return job


def _submitted_job(db: Session, user_id: int, key: str, *, locked: bool = False) -> TryonJob | None:
    query = select(TryonJob).join(TryonRequestKey, TryonRequestKey.job_id == TryonJob.id).where(
        TryonRequestKey.user_id == user_id, TryonRequestKey.request_key == key,
    )
    return db.scalar(query.with_for_update() if locked else query)


def _submit_job(
    db: Session, current: User, job: TryonJob, tasks: BackgroundTasks, key: str | None,
) -> dict:
    if key:
        lock_account(db, current.id)
        existing = _submitted_job(db, current.id, key, locked=True)
        if existing:
            db.refresh(current, with_for_update=True)
            response = {**_job_view(existing), "remaining_quota": remaining_tryons(db, current)}
            db.commit()
            return response
    balance = charge_tryon_quota(db, current, job)
    if key:
        db.add(TryonRequestKey(user_id=current.id, request_key=key, job_id=job.id))
    db.commit()
    db.refresh(job)
    tasks.add_task(run_ai_tryon_job, job.id)
    return {
        **_job_view(job),
        "remaining_quota": balance,
        "note": "已提交即梦 Seedream 4.0（Ark），生成通常需要 20–60 秒。",
    }


def _saved_looks(db: Session, user_id: int, jobs: list[TryonJob]) -> dict[str, int]:
    paths = {urlsplit(job.result_asset_url).path for job in jobs if job.result_asset_url}
    if not paths:
        return {}
    rows = db.query(Look.cover_url, func.max(Look.id)).filter(
        Look.user_id == user_id, Look.source == "ai-tryon", Look.status != "deleted",
        or_(*(Look.cover_url.endswith(path, autoescape=True) for path in sorted(paths))),
    ).group_by(Look.cover_url).all()
    saved = {}
    for cover, look_id in rows:
        path = urlsplit(cover).path
        saved[path] = max(look_id, saved.get(path, 0))
    return saved


class FeedbackInput(BaseModel):
    reason: Literal["hand_changed", "design_mismatch", "other"]


@router.post("/jobs/{job_id}/feedback")
def submit_feedback(
    job_id: int, payload: FeedbackInput,
    current: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    job = _owned_job(db, current, job_id)
    if job.status != "succeeded":
        raise HTTPException(409, "生成完成后才能反馈试戴效果")
    feedback = db.get(TryonFeedback, job_id)
    if feedback is None:
        feedback = TryonFeedback(job_id=job_id, reason=payload.reason)
        db.add(feedback)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            feedback = db.get(TryonFeedback, job_id)
            if feedback is None:
                raise
    return {"reason": feedback.reason}


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_ai_tryon_job(
    payload: AiTryonCreateRequest,
    background_tasks: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    key = f"upload:{payload.request_key}" if payload.request_key else None
    if key and (existing := _submitted_job(db, current.id, key)):
        return {**_job_view(existing), "remaining_quota": remaining_tryons(db, current)}
    if not settings.jimeng_api_key:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="服务端未配置 JIMENG_API_KEY")
    if not key and remaining_tryons(db, current) <= 0:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="AI 试戴次数已用完，可前往会员中心")

    token = uuid.uuid4().hex
    hand_url = None
    design_instructions = ""
    shape = payload.shape
    try:
        reference = payload.reference_image
        if payload.design_hand:
            shape = payload.look_snapshot.get("shape", shape)
            reference_png, design_instructions = render_design_reference(payload.look_snapshot, payload.design_hand, shape)
            reference = "data:image/png;base64," + base64.b64encode(reference_png).decode()
        hand_url, _, _ = save_input_image(current.id, token, "hand", payload.hand_image)
        reference_url, _, _ = save_input_image(current.id, token, "reference", reference)
    except ValueError as exc:
        if hand_url:
            _local_path(hand_url).unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    job = TryonJob(
        user_id=current.id,
        hand_asset_url=hand_url,
        reference_asset_url=reference_url,
        look_snapshot=payload.look_snapshot,
        fidelity_settings={
            "prompt": payload.prompt, "shape": shape,
            "design_hand": payload.design_hand, "design_instructions": design_instructions,
        },
        status="submitted",
        provider="jimeng",
    )
    try:
        response = _submit_job(db, current, job, background_tasks, key)
    except HTTPException:
        db.rollback()
        _local_path(hand_url).unlink(missing_ok=True)
        _local_path(reference_url).unlink(missing_ok=True)
        raise
    if job.id is None:
        _local_path(hand_url).unlink(missing_ok=True)
        _local_path(reference_url).unlink(missing_ok=True)
    return response


@router.post("/jobs/{job_id}/retry", status_code=status.HTTP_201_CREATED)
def retry_ai_tryon_job(
    job_id: int, background_tasks: BackgroundTasks,
    current: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    previous = _owned_job(db, current, job_id)
    if previous.provider != "jimeng" or previous.status != "failed":
        raise HTTPException(409, "只有失败的试戴任务可以重试")
    key = f"retry:{previous.id}"
    if existing := _submitted_job(db, current.id, key):
        return {**_job_view(existing), "remaining_quota": remaining_tryons(db, current)}
    if not settings.jimeng_api_key:
        raise HTTPException(503, "试戴服务暂不可用，请稍后重试")
    inputs = (previous.hand_asset_url, previous.reference_asset_url)
    if not all(url and _local_path(url).is_file() for url in inputs):
        raise HTTPException(409, "原照片已不可用，请重新上传")
    job = TryonJob(
        user_id=current.id, hand_asset_url=previous.hand_asset_url, reference_asset_url=previous.reference_asset_url,
        look_snapshot=previous.look_snapshot, fidelity_settings=previous.fidelity_settings,
        status="submitted", provider=previous.provider,
    )
    return _submit_job(db, current, job, background_tasks, key)


@router.get("/jobs/{job_id}")
def get_ai_tryon_job(
    job_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _owned_job(db, current, job_id)
    feedback = db.get(TryonFeedback, job.id)
    return {**_job_view(job), "remaining_quota": remaining_tryons(db, current),
            "feedback_reason": feedback.reason if feedback else None,
            "saved_look_id": _saved_looks(db, current.id, [job]).get(urlsplit(job.result_asset_url or "").path)}


@router.get("/jobs")
def list_ai_tryon_jobs(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = (
        db.query(TryonJob)
        .filter(TryonJob.user_id == current.id, TryonJob.provider == "jimeng")
        .order_by(TryonJob.created_at.desc(), TryonJob.id.desc())
        .limit(20)
        .all()
    )
    saved = _saved_looks(db, current.id, jobs)
    return {"jobs": [
        {**_job_view(job), "saved_look_id": saved.get(urlsplit(job.result_asset_url or "").path)}
        for job in jobs
    ], "remaining_quota": remaining_tryons(db, current)}


def _create_look(db: Session, user: User, job: TryonJob, title: str) -> Look:
    snapshot = job.look_snapshot or {}
    look = Look(
        user_id=user.id,
        name=title[:80],
        subtitle="即梦 AI · Seedream 4.0 · AI 上手图",
        shape=str((job.fidelity_settings or {}).get("shape") or "almond"),
        nails=(snapshot.get("nails") if isinstance(snapshot, dict) else None) or {},
        cover_url=public_media_url(job.result_asset_url),
        status="draft",
        source="ai-tryon",
    )
    db.add(look)
    db.flush()
    return look


@router.post("/jobs/{job_id}/save")
def save_ai_tryon_result(
    job_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _owned_job(db, current, job_id)
    if job.status != "succeeded" or not job.result_asset_url:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="结果尚未生成完成")
    lock_account(db, current.id)
    look = db.scalar(select(Look).where(
        Look.user_id == current.id, Look.source == "ai-tryon", Look.status != "deleted",
        Look.cover_url.endswith(urlsplit(job.result_asset_url).path, autoescape=True),
    ).order_by(Look.id.desc()).limit(1).with_for_update())
    if look is None:
        title = f"AI 上手图 · {datetime.now().strftime('%m月%d日')}"
        look = _create_look(db, current, job, title)
    db.commit()
    db.refresh(look)
    return {"ok": True, "look": look_public(look), "look_id": look.id, "cover_url": look.cover_url}


@router.post("/jobs/{job_id}/publish")
def publish_ai_tryon_result(
    job_id: int,
    payload: AiTryonPublishRequest,
    background: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _owned_job(db, current, job_id)
    if job.status != "succeeded" or not job.result_asset_url:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="结果尚未生成完成")
    if payload.request_key:
        key = "key:" + payload.request_key
    else:
        content = json.dumps([payload.title, payload.caption, payload.tags[:8]], ensure_ascii=False)
        key = "legacy:" + hashlib.sha256(content.encode()).hexdigest()
    lock_account(db, current.id)
    receipt = db.get(TryonPublication, (current.id, job.id, key), with_for_update=True)
    if receipt:
        post_id = receipt.post_id
        db.commit()
        post = db.get(Post, post_id)
        look = db.get(Look, post.look_id)
        return {"ok": True, "post": post_public(post, current, look, liked=False, favorited=False, comments=0),
                "look_id": look.id}
    look = _create_look(db, current, job, payload.title)
    look.status = "published"
    post = Post(
        user_id=current.id,
        look_id=look.id,
        title=payload.title[:80],
        caption=payload.caption,
        tags=payload.tags[:8],
        cover_url=public_media_url(job.result_asset_url),
        images=[public_media_url(job.result_asset_url)],
        status="published",
        visibility="public",
        embedding_status="pending",
    )
    db.add(post)
    db.flush()
    db.add(TryonPublication(user_id=current.id, job_id=job.id, request_key=key, post_id=post.id))
    db.commit()
    db.refresh(post)
    background.add_task(sync_posts, post.id)
    return {
        "ok": True,
        "post": post_public(post, current, look, liked=False, favorited=False, comments=0),
        "look_id": look.id,
    }


@router.post("/jobs/{job_id}/draft", status_code=status.HTTP_201_CREATED)
def save_ai_tryon_draft(
    job_id: int,
    payload: TryonDraftRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """把 AI 上手图存进发布草稿箱，稍后再补文案发布。"""
    job = _owned_job(db, current, job_id)
    if job.status != "succeeded" or not job.result_asset_url:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="结果尚未生成完成")
    lock_account(db, current.id)
    image_url = public_media_url(job.result_asset_url)
    title = payload.title.strip() or f"AI 上手图 · {datetime.now().strftime('%m月%d日')}"

    existing = (
        db.query(PostDraft)
        .filter(PostDraft.user_id == current.id, PostDraft.ai_job_id == job.id)
        .with_for_update().first()
    )
    if existing:
        existing.images = [image_url]
        existing.title = title[:80]
        if payload.caption.strip():
            existing.caption = payload.caption.strip()
        if payload.tags:
            existing.tags = [tag.strip() for tag in payload.tags if tag.strip()][:8]
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return {"draft": _draft_public(db, existing), "created": False}

    total = db.query(PostDraft).filter(PostDraft.user_id == current.id).count()
    if total >= DRAFT_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"草稿箱已满（最多 {DRAFT_LIMIT} 条），先清理一些再存吧",
        )

    draft = PostDraft(
        user_id=current.id,
        title=title[:80],
        caption=payload.caption.strip(),
        tags=[tag.strip() for tag in payload.tags if tag.strip()][:8],
        images=[image_url],
        ai_job_id=job.id,
        source="ai-tryon",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return {"draft": _draft_public(db, draft), "created": True}


@router.get("/jobs/{job_id}/download")
def download_ai_tryon_result(
    job_id: int,
    inline: bool = False,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """下载本人的生成图；默认作为附件，inline=1 时内联预览。"""
    job = _owned_job(db, current, job_id)
    if job.status != "succeeded" or not job.result_asset_url:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="结果尚未生成完成")
    path = _local_path(job.result_asset_url)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="结果文件已不存在")
    suffix = path.suffix or ".jpg"
    media_type = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    stamp = (job.finished_at or job.created_at or datetime.utcnow()).strftime("%Y%m%d")
    filename = f"jiayu-ai-{stamp}-{job.id}{suffix}"
    return FileResponse(
        path,
        media_type=media_type,
        filename=filename,
        content_disposition_type="inline" if inline else "attachment",
    )
