from __future__ import annotations
from app.clock import db_now

from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import community_index
from ..config import settings
from ..db import get_db
from ..deps import client_meta, get_current_admin
from ..membership_service import active_order, utcnow
from ..salon_models import Merchant
from ..models import (
    AdminUser,
    AuditLog,
    Color,
    Comment,
    Look,
    MembershipOrder,
    Post,
    Report,
    TryonJob,
    TryonDiagnostics,
    TryonFeedback,
    TryonMembershipCharge,
    User,
    UserIdentity,
)
from ..schemas import (
    AdminCommentPatch,
    AdminLoginRequest,
    AdminPostPatch,
    AdminReportPatch,
    AdminUserPatch,
    ColorCreateRequest,
    ColorUpdateRequest,
)
from ..security import create_access_token, verify_password
from ..serializers import audit_public, iso, look_public, user_public
from .phone_auth import PhoneRequest, account_phone

from ..repositories.accounts import _audit
from ..services import quota

router = APIRouter(prefix=f"{settings.api_prefix}/admin", tags=["admin"])




@router.post("/auth/login")
def admin_login(payload: AdminLoginRequest, request: Request, db: Session = Depends(get_db)):
    admin = db.query(AdminUser).filter(AdminUser.username == payload.username).first()
    if not admin or admin.status != "active" or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    admin.last_login_at = db_now()
    _audit(db, admin, request, "admin.login", "admin", admin.id)
    db.commit()
    return {
        "access_token": create_access_token(admin.id, "admin"),
        "token_type": "bearer",
        "admin": {
            "id": admin.id,
            "username": admin.username,
            "display_name": admin.display_name,
        },
    }


@router.get("/me")
def admin_me(admin: AdminUser = Depends(get_current_admin)):
    return {
        "id": admin.id,
        "username": admin.username,
        "display_name": admin.display_name,
        "last_login_at": iso(admin.last_login_at),
    }


@router.get("/overview")
def overview(admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    beijing = timezone(timedelta(hours=8))
    today = datetime.now(beijing).replace(hour=0, minute=0, second=0, microsecond=0)
    today = today.astimezone(UTC).replace(tzinfo=None)
    tomorrow = today + timedelta(days=1)
    jobs_today = TryonJob.created_at >= today, TryonJob.created_at < tomorrow
    total_users = db.query(func.count(User.id)).filter(User.status != "deleted").scalar() or 0
    new_users = db.query(func.count(User.id)).filter(User.created_at >= today, User.created_at < tomorrow).scalar() or 0
    published_posts = db.query(func.count(Post.id)).filter(Post.status == "published", Post.visibility == "public").scalar() or 0
    pending_reports = db.query(func.count(Report.id)).filter(Report.status == "pending").scalar() or 0
    pending_merchants = db.query(func.count(Merchant.id)).filter(Merchant.status == "pending").scalar() or 0
    jobs = dict(db.query(TryonJob.status, func.count(TryonJob.id)).filter(*jobs_today).group_by(TryonJob.status).all())
    index_pending = (
        db.query(func.count(Post.id))
        .filter(Post.status == "published", Post.embedding_status.in_(["pending", "failed"]))
        .scalar()
        or 0
    )
    index_done = (
        db.query(func.count(Post.id))
        .filter(Post.status == "published", Post.embedding_status == "indexed")
        .scalar()
        or 0
    )
    recent_logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(6).all()
    return {
        "stats": {
            "total_users": total_users,
            "new_users_today": new_users,
            "published_posts": published_posts,
            "pending_reports": pending_reports,
            "pending_merchants": pending_merchants,
            "generations_today": sum(jobs.values()),
            "generations_succeeded_today": jobs.get("succeeded", 0),
            "generations_failed_today": jobs.get("failed", 0),
            "index_pending": index_pending,
            "index_done": index_done,
        },
        "recent_audits": [audit_public(log) for log in recent_logs],
    }


def _admin_user_row(db: Session, user: User, phone: str | None) -> dict:
    public_posts = db.query(func.count(Post.id)).filter(Post.user_id == user.id, Post.status == "published").scalar() or 0
    return {
        **user_public(user),
        "status": user.status,
        "generation_quota": user.generation_quota,
        "public_post_count": int(public_posts),
        "phone_masked": f"{phone[:3]}****{phone[-4:]}" if phone else None,
    }


@router.get("/users")
def list_users(
    q: str | None = None,
    user_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(User.nickname.like(like), User.handle.like(like)))
    if user_status:
        query = query.filter(User.status == user_status)
    total = query.count()
    users = query.order_by(User.created_at.desc(), User.id.desc()).offset(offset).limit(limit).all()
    phones = {}
    if users:
        identities = db.query(UserIdentity.user_id, UserIdentity.openid).filter(
            UserIdentity.provider == "phone", UserIdentity.user_id.in_([user.id for user in users]),
        ).order_by(UserIdentity.id).all()
        for user_id, phone in identities:
            phones.setdefault(user_id, phone)
    return {"users": [_admin_user_row(db, user, phones.get(user.id)) for user in users], "total": total}


@router.post("/users/phone-lookup")
def lookup_user_phone(
    payload: PhoneRequest, response: Response,
    admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db),
):
    user = db.query(User).join(UserIdentity, UserIdentity.user_id == User.id).filter(
        UserIdentity.provider == "phone", UserIdentity.openid == payload.phone,
    ).one_or_none()
    response.headers["Cache-Control"] = "no-store"
    return {"users": [_admin_user_row(db, user, payload.phone)] if user else [], "total": int(user is not None)}


@router.post("/users/{user_id}/phone")
def reveal_user_phone(
    user_id: int, request: Request, response: Response,
    admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db),
):
    if not db.get(User, user_id):
        raise HTTPException(404, "用户不存在")
    phone = account_phone(db, user_id)
    if not phone:
        raise HTTPException(404, "该用户未绑定手机号")
    _audit(db, admin, request, "user.phone_view", "user", user_id)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"phone": phone}


@router.get("/tryon-jobs")
def list_tryon_jobs(
    user_id: int | None = Query(default=None, ge=1),
    job_id: int | None = Query(default=None, ge=1),
    job_status: Literal["pending", "submitted", "processing", "succeeded", "failed"] | None = Query(default=None, alias="status"),
    start_date: date | None = None,
    end_date: date | None = None,
    feedback_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db),
):
    beijing = timezone(timedelta(hours=8))
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "开始日期不能晚于结束日期")
    if start_date in {date.min, date.max} or end_date in {date.min, date.max}:
        raise HTTPException(422, "日期超出查询范围")
    query = (db.query(TryonJob, User.nickname, TryonDiagnostics, TryonFeedback, TryonMembershipCharge.job_id)
             .join(User, User.id == TryonJob.user_id)
             .outerjoin(TryonDiagnostics, TryonDiagnostics.job_id == TryonJob.id)
             .outerjoin(TryonFeedback, TryonFeedback.job_id == TryonJob.id)
             .outerjoin(TryonMembershipCharge, TryonMembershipCharge.job_id == TryonJob.id))
    if user_id:
        query = query.filter(TryonJob.user_id == user_id)
    if job_id:
        query = query.filter(TryonJob.id == job_id)
    if job_status:
        query = query.filter(TryonJob.status == job_status)
    if start_date:
        start = datetime.combine(start_date, time.min, tzinfo=beijing).astimezone(UTC).replace(tzinfo=None)
        query = query.filter(TryonJob.created_at >= start)
    if end_date:
        end = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=beijing).astimezone(UTC).replace(tzinfo=None)
        query = query.filter(TryonJob.created_at < end)
    if feedback_only:
        query = query.filter(TryonFeedback.job_id.is_not(None))

    total = query.count()
    jobs = []
    now = utcnow()
    for job, nickname, diagnostics, feedback, membership_charge in query.order_by(
        TryonJob.created_at.desc(), TryonJob.id.desc(),
    ).offset(offset).limit(limit):
        duration = (job.finished_at - job.started_at).total_seconds() if job.finished_at and job.started_at else None
        quota_source = diagnostics.quota_source if diagnostics else None
        if not quota_source:
            quota_source = "membership" if membership_charge else "free" if job.quota_charged else None
        if job.quota_charged:
            quota_state = "charged"
        elif (diagnostics and diagnostics.refunded_at) or membership_charge:
            quota_state = "refunded"
        else:
            quota_state = "unknown"
        jobs.append({
            "id": job.id, "user_id": job.user_id, "nickname": nickname,
            "status": job.status, "provider": job.provider, "created_at": iso(job.created_at),
            "started_at": iso(job.started_at), "finished_at": iso(job.finished_at),
            "duration_seconds": max(0, round(duration)) if duration is not None else None,
            "pending_seconds": max(0, round((now - job.created_at).total_seconds()))
            if job.status in {"pending", "submitted", "processing"} else None,
            "attempts": diagnostics.attempts if diagnostics else None,
            "failure_code": diagnostics.failure_code if diagnostics else None,
            "quota_source": quota_source, "quota_state": quota_state,
            "refunded_at": iso(diagnostics.refunded_at) if diagnostics else None,
            "feedback": {"reason": feedback.reason, "created_at": iso(feedback.created_at)} if feedback else None,
        })
    return {"jobs": jobs, "total": total}


@router.get("/users/{user_id}/membership")
def user_membership(user_id: int, admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    current = active_order(db, user_id, utcnow())
    from ..models import MembershipSandboxTrade
    from .membership import order_view
    orders = db.query(MembershipOrder, MembershipSandboxTrade).outerjoin(MembershipSandboxTrade).filter(
        MembershipOrder.user_id == user_id).order_by(
        MembershipOrder.created_at.desc(), MembershipOrder.id.desc()
    ).limit(10).all()
    return {
        "free_remaining": user.generation_quota,
        "member_remaining": current.remaining_tryons if current else 0,
        "expires_at": iso(current.expires_at) if current else None,
        "orders": [order_view(order, trade) for order, trade in orders],
    }


@router.patch("/users/{user_id}")
def patch_user(
    user_id: int,
    payload: AdminUserPatch,
    request: Request,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return quota.update_user(db, user_id, payload, request, admin)


@router.get("/posts")
def list_posts(
    q: str | None = None,
    post_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Post).filter(Post.status != "draft")
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Post.title.like(like), Post.caption.like(like)))
    if post_status:
        query = query.filter(Post.status == post_status)
    total = query.count()
    posts = query.order_by(Post.created_at.desc(), Post.id.desc()).offset(offset).limit(limit).all()
    result = []
    for post in posts:
        author = db.get(User, post.user_id)
        look = db.get(Look, post.look_id)
        comments = db.query(func.count(Comment.id)).filter(Comment.post_id == post.id).scalar() or 0
        result.append(
            {
                "id": post.id,
                "title": post.title,
                "caption": post.caption,
                "cover_url": post.cover_url or next(iter(post.images or []), None),
                "tags": post.tags or [],
                "status": post.status,
                "featured": post.featured,
                "like_count": post.like_count,
                "comment_count": int(comments),
                "embedding_status": post.embedding_status,
                "author": user_public(author) if author else None,
                "look": look_public(look) if look else None,
                "created_at": iso(post.created_at),
            }
        )
    return {"posts": result, "total": total}


def _review_post(db: Session, post: Post | None) -> dict | None:
    if not post:
        return None
    author = db.get(User, post.user_id)
    return {
        "id": post.id, "title": post.title, "caption": post.caption, "status": post.status,
        "images": post.images or ([post.cover_url] if post.cover_url else []),
        "author": user_public(author) if author else None,
    }


@router.get("/posts/{post_id}")
def review_post(post_id: int, admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    post = _review_post(db, db.get(Post, post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="作品不存在")
    return post


@router.patch("/posts/{post_id}")
def patch_post(
    post_id: int,
    payload: AdminPostPatch,
    request: Request,
    background: BackgroundTasks,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="作品不存在")
    before = {"status": post.status, "featured": post.featured}
    if payload.status is not None:
        post.status = payload.status
        if payload.status != "published":
            post.embedding_status = "hidden"
        elif post.embedding_status == "hidden":
            post.embedding_status = "pending"
    if payload.featured is not None:
        post.featured = payload.featured
    _audit(
        db,
        admin,
        request,
        "post.update",
        "post",
        post.id,
        before=before,
        after={"status": post.status, "featured": post.featured},
    )
    if payload.status is not None:
        community_index.enqueue(db, post_id)
    db.commit()
    return {"ok": True, "id": post.id, "status": post.status, "featured": post.featured,
            "embedding_status": post.embedding_status}


@router.get("/comments")
def list_comments(
    comment_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=40, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Comment)
    if comment_status:
        query = query.filter(Comment.status == comment_status)
    total = query.count()
    comments = query.order_by(Comment.created_at.desc(), Comment.id.desc()).offset(offset).limit(limit).all()
    result = []
    for comment in comments:
        user = db.get(User, comment.user_id)
        post = db.get(Post, comment.post_id)
        result.append(
            {
                "id": comment.id,
                "content": comment.content,
                "status": comment.status,
                "author": user_public(user) if user else None,
                "post_id": comment.post_id,
                "post_title": post.title if post else "",
                "created_at": iso(comment.created_at),
            }
        )
    return {"comments": result, "total": total}


@router.patch("/comments/{comment_id}")
def patch_comment(
    comment_id: int,
    payload: AdminCommentPatch,
    request: Request,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    before = {"status": comment.status}
    comment.status = payload.status
    _audit(db, admin, request, "comment.update", "comment", comment.id, before=before, after={"status": comment.status})
    db.commit()
    return {"ok": True, "id": comment.id, "status": comment.status}


@router.get("/reports")
def list_reports(
    report_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=40, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Report)
    if report_status:
        query = query.filter(Report.status == report_status)
    total = query.count()
    order = (Report.created_at.asc(), Report.id.asc()) if report_status == "pending" else (Report.created_at.desc(), Report.id.desc())
    reports = query.order_by(*order).offset(offset).limit(limit).all()
    result = []
    for report in reports:
        reporter = db.get(User, report.reporter_user_id)
        result.append(
            {
                "id": report.id,
                "target_type": report.target_type,
                "target_id": report.target_id,
                "reason": report.reason,
                "status": report.status,
                "reporter": user_public(reporter) if reporter else None,
                "created_at": iso(report.created_at),
            }
        )
    return {"reports": result, "total": total}


def _report_target(db: Session, report: Report, *, lock: bool = False) -> Post | Comment | None:
    if report.target_type == "post":
        return db.get(Post, report.target_id, with_for_update=lock)
    if report.target_type == "comment":
        return db.get(Comment, report.target_id, with_for_update=lock)
    return None


@router.get("/reports/{report_id}")
def review_report(report_id: int, admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="举报不存在")
    target = _report_target(db, report)
    comment = target if isinstance(target, Comment) else None
    post = db.get(Post, comment.post_id) if comment else target
    latest = db.query(AuditLog).filter_by(target_type="report", target_id=str(report_id), action="report.update").order_by(
        AuditLog.id.desc()
    ).first()
    return {
        "post": _review_post(db, post),
        "comment": {"id": comment.id, "content": comment.content, "status": comment.status} if comment else None,
        "has_target": target is not None,
        "note": (audit_public(latest).get("after") or {}).get("note", "") if latest else "",
    }


@router.patch("/reports/{report_id}")
def patch_report(
    report_id: int,
    payload: AdminReportPatch,
    request: Request,
    background: BackgroundTasks,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id, with_for_update=True)
    if not report:
        raise HTTPException(status_code=404, detail="举报不存在")
    before = {"status": report.status}
    if report.status != "pending" and (payload.hide_target or payload.status != "pending"):
        raise HTTPException(status_code=409, detail="举报已处理，请刷新")
    if payload.hide_target:
        if payload.status != "resolved":
            raise HTTPException(status_code=422, detail="下架内容时需将举报标为已处理")
        target = _report_target(db, report, lock=True)
        if not target or target.status == "deleted":
            raise HTTPException(status_code=409, detail="举报对象不可下架")
        previous = {"status": target.status}
        target.status = "hidden"
        if isinstance(target, Post):
            target.embedding_status = "hidden"
        _audit(db, admin, request, f"{report.target_type}.update", report.target_type, report.target_id,
               before=previous, after={"status": "hidden", "report_id": report.id})
    report.status = payload.status
    report.handled_at = utcnow() if payload.status != "pending" else None
    _audit(db, admin, request, "report.update", "report", report.id, before=before,
           after={"status": report.status, "note": payload.note.strip(), "hide_target": payload.hide_target})
    if payload.hide_target and isinstance(target, Post):
        community_index.enqueue(db, target.id)
    db.commit()
    return {"ok": True, "id": report.id, "status": report.status}


@router.get("/colors")
def admin_colors(admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    colors = db.query(Color).order_by(Color.sort_order, Color.id).all()
    return {
        "colors": [
            {
                "id": color.id,
                "brand": color.brand,
                "code": color.code,
                "name": color.name,
                "hex": color.hex,
                "color_family": color.color_family,
                "finish": color.finish,
                "status": color.status,
                "sort_order": color.sort_order,
                "is_new": bool(color.is_new),
                "updated_at": iso(color.updated_at),
            }
            for color in colors
        ]
    }


@router.post("/colors", status_code=status.HTTP_201_CREATED)
def create_color(
    payload: ColorCreateRequest,
    request: Request,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if db.query(Color).filter(Color.code == payload.code).first():
        raise HTTPException(status_code=409, detail="色号已存在")
    color = Color(**payload.model_dump())
    db.add(color)
    db.flush()
    _audit(db, admin, request, "color.create", "color", color.id, after=payload.model_dump())
    db.commit()
    db.refresh(color)
    return {"ok": True, "id": color.id}


@router.patch("/colors/{color_id}")
def update_color(
    color_id: int,
    payload: ColorUpdateRequest,
    request: Request,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    color = db.get(Color, color_id)
    if not color:
        raise HTTPException(status_code=404, detail="颜色不存在")
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    before = {key: getattr(color, key) for key in updates.keys()}
    for key, value in updates.items():
        setattr(color, key, value)
    _audit(db, admin, request, "color.update", "color", color.id, before=before, after=updates)
    db.commit()
    return {"ok": True, "id": color.id}


@router.post("/index/rebuild")
def rebuild_index(
    request: Request,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not community_index.enabled():
        raise HTTPException(503, "请先配置并启用社区向量检索")
    try:
        indexed, failed = community_index.rebuild_public_index(db)
    except community_index.INDEX_ERRORS:
        raise HTTPException(503, "无法连接社区向量索引，请稍后重试") from None
    now = db_now()
    _audit(db, admin, request, "index.rebuild", "index", "community_posts",
           after={"count": indexed, "failed": failed})
    db.commit()
    return {"ok": failed == 0, "indexed": indexed, "failed": failed, "indexed_at": iso(now), "mode": "qdrant"}


@router.get("/audit-logs")
def audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    total = query.count()
    logs = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).offset(offset).limit(limit).all()
    return {"logs": [audit_public(log) for log in logs], "total": total}


@router.get('/index/inspection')
def index_inspection(after:int=0, admin:AdminUser=Depends(get_current_admin), db:Session=Depends(get_db)):
    return community_index.inspect_index(db,after)


@router.post('/index/repair')
def repair_index(request:Request, post_id:int|None=None, after:int=0,
                 admin:AdminUser=Depends(get_current_admin), db:Session=Depends(get_db)):
    if post_id is not None:
        if not db.get(Post,post_id):
            raise HTTPException(404,'帖子不存在')
        community_index.enqueue(db,post_id)
        result={'ids':[post_id]}
    else:
        result=community_index.inspect_index(db,after,True)
    _audit(db,admin,request,'index.repair','index','community_posts',after=result)
    db.commit()
    return result


@router.get('/metrics/tryon')
def tryon_metrics(admin:AdminUser=Depends(get_current_admin),db:Session=Depends(get_db)):
    jobs=db.query(TryonJob).filter(TryonJob.provider=='jimeng')
    counts=dict(jobs.with_entities(TryonJob.status,func.count()).filter(
        TryonJob.status.in_(['submitted','processing'])).group_by(TryonJob.status).all())
    recent=jobs.with_entities(TryonJob.started_at,TryonJob.finished_at).filter(
        TryonJob.started_at.is_not(None),TryonJob.finished_at.is_not(None)).order_by(TryonJob.id.desc()).limit(100)
    durations=sorted((end-start).total_seconds() for start,end in recent)
    return dict(queued=counts.get('submitted',0),processing=counts.get('processing',0),
                sample_size=len(durations),p95_seconds=durations[(len(durations)*95-1)//100] if durations else None)


@router.get("/metrics/system")
def system_metrics(admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    from ..observability import summary
    return summary(db)


@router.post("/membership/orders/{order_id}/reconcile")
def reconcile_membership(order_id: str, request: Request, admin: AdminUser = Depends(get_current_admin),
                         db: Session = Depends(get_db)):
    from .membership import reconcile_order
    from ..models import MembershipOrder, MembershipSandboxTrade
    row = db.query(MembershipOrder, MembershipSandboxTrade).join(MembershipSandboxTrade).filter(
        MembershipOrder.id == order_id).first()
    if not row or not settings.sandbox_payment_available(row[0].user_id):
        raise HTTPException(404, "沙箱订单不存在")
    def record():
        _audit(db, admin, request, "membership.reconcile", "order", order_id)
    return reconcile_order(db, *row, audit=record)
