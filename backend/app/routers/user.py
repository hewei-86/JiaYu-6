from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..community_index import public_works, sync_posts
from ..config import settings
from ..db import get_db
from ..deps import get_current_user, get_optional_user
from ..models import Color, Comment, Favorite, Follow, Like, Look, LookClientKey, PhonePassword, Post, TryonJob, User, UserIdentity
from ..schemas import (
    CommentCreateRequest,
    DemoLoginRequest,
    ImageUploadRequest,
    LookCreateRequest,
    PostCreateRequest,
    ProfileUpdateRequest,
    TryonJobRequest,
)
from ..security import create_access_token
from ..serializers import comment_public, iso, look_public, post_public, user_public
from ..ai_tryon_service import public_media_url
from .phone_auth import account_phone

router = APIRouter(prefix=settings.api_prefix, tags=["user"])


def _post_payload(db: Session, post: Post, viewer: User | None = None) -> dict:
    author = db.get(User, post.user_id)
    look = db.get(Look, post.look_id)
    liked = bool(viewer and db.query(Like).filter(Like.user_id == viewer.id, Like.post_id == post.id).first())
    favorited = bool(
        viewer and db.query(Favorite).filter(Favorite.user_id == viewer.id, Favorite.post_id == post.id).first()
    )
    comments = db.query(func.count(Comment.id)).filter(
        Comment.post_id == post.id, Comment.status == "published"
    ).scalar() or 0
    return post_public(post, author, look, liked=liked, favorited=favorited, comments=int(comments))


@router.post("/auth/demo")
def demo_login(payload: DemoLoginRequest, db: Session = Depends(get_db)):
    """开发/演示登录。

    传入 handle 可切换到某个已有账号（种子作者），方便验证关注与私信；
    不传则使用默认的 @linwan。
    """
    if not settings.demo_login_enabled:
        raise HTTPException(status_code=404, detail="演示登录未开启")
    handle = (payload.handle or "").strip() or "@linwan"
    if not handle.startswith("@"):
        handle = f"@{handle}"
    user = db.query(User).filter(User.handle == handle).first()
    if handle != "@linwan" and (
        not user or not db.query(UserIdentity).filter_by(user_id=user.id, provider="seed").first()
    ):
        raise HTTPException(status_code=404, detail="账号不存在")
    if not user:
        user = User(nickname="林晚", handle="@linwan", bio="在咖啡、花和指甲之间，认真生活。")
        db.add(user)
        db.commit()
        db.refresh(user)
    if payload.nickname and payload.nickname.strip():
        user.nickname = payload.nickname.strip()[:40]
        db.commit()
        db.refresh(user)
    token = create_access_token(user.id, "user", auth_method="demo")
    return {"access_token": token, "token_type": "bearer", "user": user_public(user)}


@router.get("/users/me")
def me(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    follower_count = db.query(func.count(Follow.id)).filter(Follow.following_id == current.id).scalar() or 0
    following_count = db.query(func.count(Follow.id)).filter(Follow.follower_id == current.id).scalar() or 0
    phone = account_phone(db, current.id)
    return {
        **user_public(current),
        "follower_count": int(follower_count),
        "following_count": int(following_count),
        "phone_masked": f"{phone[:3]}****{phone[-4:]}" if phone else None,
        "has_password": db.get(PhonePassword, current.id) is not None,
    }


@router.put("/users/me")
def update_me(
    payload: ProfileUpdateRequest, current: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    if payload.avatar_data is not None:
        current.avatar_url = _store_avatar(payload.avatar_data, current)
    current.nickname = payload.nickname
    current.bio = payload.bio
    db.commit()
    return me(current, db)


@router.get("/users/by-handle/{handle}")
def user_by_handle(handle: str, db: Session = Depends(get_db)):
    normalized = handle if handle.startswith("@") else f"@{handle}"
    user = db.query(User).filter(User.handle == normalized).first()
    if not user or user.status != "active":
        raise HTTPException(status_code=404, detail="用户不存在")
    return user_public(user)


@router.get("/users/{user_id}/public")
def public_user(
    user_id: int,
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_optional_user),
):
    user = db.get(User, user_id)
    if not user or user.status != "active":
        raise HTTPException(status_code=404, detail="用户不存在")
    posts = (
        db.query(Post)
        .filter(Post.user_id == user.id, Post.status == "published", Post.visibility == "public")
        .order_by(Post.created_at.desc())
        .all()
    )
    follower_count = db.query(func.count(Follow.id)).filter(Follow.following_id == user.id).scalar() or 0
    following_count = db.query(func.count(Follow.id)).filter(Follow.follower_id == user.id).scalar() or 0
    is_following = bool(
        viewer and db.query(Follow).filter(Follow.follower_id == viewer.id, Follow.following_id == user.id).first()
    )
    return {
        "user": user_public(user),
        "posts": [_post_payload(db, post, viewer) for post in posts],
        "stats": {
            "post_count": len(posts),
            "follower_count": int(follower_count),
            "following_count": int(following_count),
        },
        "is_following": is_following,
        "is_self": bool(viewer and viewer.id == user.id),
    }


@router.post("/users/{user_id}/follow")
def toggle_follow(
    user_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user_id == current.id:
        raise HTTPException(status_code=400, detail="不能关注自己")
    target = db.get(User, user_id)
    if not target or target.status != "active":
        raise HTTPException(status_code=404, detail="用户不存在")
    existing = db.query(Follow).filter(Follow.follower_id == current.id, Follow.following_id == user_id).first()
    if existing:
        db.delete(existing)
        following = False
    else:
        db.add(Follow(follower_id=current.id, following_id=user_id))
        following = True
    db.commit()
    follower_count = db.query(func.count(Follow.id)).filter(Follow.following_id == user_id).scalar() or 0
    return {"following": following, "follower_count": int(follower_count)}


@router.get("/users/{user_id}/followers")
def list_followers(user_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(User)
        .join(Follow, Follow.follower_id == User.id)
        .filter(Follow.following_id == user_id)
        .order_by(Follow.created_at.desc())
        .all()
    )
    return {"users": [user_public(item) for item in rows]}


@router.get("/users/{user_id}/following")
def list_following(user_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(User)
        .join(Follow, Follow.following_id == User.id)
        .filter(Follow.follower_id == user_id)
        .order_by(Follow.created_at.desc())
        .all()
    )
    return {"users": [user_public(item) for item in rows]}


ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.post("/uploads", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    current: User = Depends(get_current_user),
):
    content_type = (file.content_type or "").lower()
    suffix = ALLOWED_IMAGE_TYPES.get(content_type)
    if not suffix:
        raise HTTPException(status_code=400, detail="只支持 jpg / png / webp 图片")
    data = await file.read()
    return _store_image(data, suffix, current)


def _store_image(data: bytes, suffix: str, current: User, collection: str = "posts") -> dict:
    if not data:
        raise HTTPException(status_code=400, detail="图片内容为空")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="单张图片不能超过 10MB")
    root = Path(settings.media_root)
    if not root.is_absolute():
        root = Path(__file__).resolve().parents[2] / root
    folder = root / collection / str(current.id)
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{suffix}"
    (folder / filename).write_bytes(data)
    relative = f"/media/{collection}/{current.id}/{filename}"
    return {"url": public_media_url(relative), "path": relative}


def _store_avatar(value: str, current: User) -> str:
    header, separator, encoded = value.partition(",")
    suffix = ALLOWED_IMAGE_TYPES.get(header.removeprefix("data:").removesuffix(";base64"))
    if not separator or not suffix or not header.startswith("data:") or not header.endswith(";base64"):
        raise HTTPException(status_code=400, detail="头像只支持 JPG、PNG 或 WebP")
    try:
        data = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="头像图片无法读取") from exc
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="头像图片不能超过 2 MB")
    raster = (
        suffix == ".jpg" and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")
        or suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n") and data[-8:-4] == b"IEND"
        or suffix == ".webp" and len(data) >= 16 and data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    )
    if not raster:
        raise HTTPException(status_code=400, detail="头像图片无法读取")
    return _store_image(data, suffix, current, collection="avatars")["url"]


@router.post("/uploads/base64", status_code=status.HTTP_201_CREATED)
def upload_image_base64(payload: ImageUploadRequest, current: User = Depends(get_current_user)):
    value = payload.data.strip()
    suffix = ".jpg"
    encoded = value
    if value.startswith("data:"):
        header, _, body = value.partition(",")
        mime = header[5:].split(";")[0].lower()
        suffix = ALLOWED_IMAGE_TYPES.get(mime) or ""
        encoded = body
        if not suffix:
            raise HTTPException(status_code=400, detail="只支持 jpg / png / webp 图片")
    try:
        data = base64.b64decode(encoded, validate=False)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="图片解析失败") from exc
    return _store_image(data, suffix, current)




@router.get("/colors")
def list_colors(
    family: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Color).filter(Color.status == "active")
    if family:
        query = query.filter(Color.color_family == family)
    colors = query.order_by(Color.sort_order, Color.id).all()
    return {
        "colors": [
            {
                "id": color.id,
                "brand": color.brand,
                "code": color.code,
                "name": color.name,
                "hex": color.hex,
                "family": color.color_family,
                "is_new": bool(color.is_new),
                "finish": color.finish,
                "sort_order": color.sort_order,
            }
            for color in colors
        ]
    }


@router.get("/looks")
def list_looks(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    looks = db.query(Look).filter(Look.user_id == current.id, Look.status != "deleted").order_by(Look.updated_at.desc()).all()
    published = dict(db.query(Post.look_id, func.max(Post.id)).filter(
        Post.user_id == current.id, Post.status == "published", Post.visibility == "public",
    ).group_by(Post.look_id).all())
    keys = {key.look_id: key.client_key for key in db.query(LookClientKey).filter_by(user_id=current.id)}
    return {"looks": [
        {**look_public(look), "client_key": keys.get(look.id), "published_post_id": published.get(look.id)}
        for look in looks
    ]}


def _look_from_client_key(db: Session, user_id: int, client_key: str) -> Look | None:
    key = db.get(LookClientKey, (user_id, client_key))
    look = db.get(Look, key.look_id) if key else None
    if look and look.status == "deleted":
        raise HTTPException(status_code=410, detail="作品已在其他设备删除")
    return look


@router.post("/looks", status_code=status.HTTP_201_CREATED)
def create_look(
    payload: LookCreateRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
    try:
        if payload.client_key:
            db.flush()
            db.add(LookClientKey(user_id=current.id, client_key=payload.client_key, look_id=look.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        if payload.client_key:
            existing = _look_from_client_key(db, current.id, payload.client_key)
            if existing:
                return {**look_public(existing), "reused": True}
        raise
    db.refresh(look)
    return look_public(look)


@router.get("/looks/{look_id}")
def get_look(look_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    look = db.get(Look, look_id)
    if not look or look.user_id != current.id or look.status == "deleted":
        raise HTTPException(status_code=404, detail="作品不存在")
    return look_public(look)


@router.put("/looks/{look_id}")
def update_look(
    look_id: int,
    payload: LookCreateRequest,
    background: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    look = db.get(Look, look_id)
    if not look or look.user_id != current.id or look.status == "deleted":
        raise HTTPException(status_code=404, detail="作品不存在")
    look.name = payload.name
    look.subtitle = payload.subtitle
    look.shape = payload.shape
    if payload.nails is not None:
        look.nails = payload.nails
    posts = public_works(db).filter(Post.look_id == look.id).all()
    for post, _ in posts:
        post.embedding_status, post.indexed_at = "pending", None
    db.commit()
    background.add_task(sync_posts, *(post.id for post, _ in posts))
    db.refresh(look)
    return look_public(look)


@router.delete("/looks/{look_id}")
def delete_look(look_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    look = db.get(Look, look_id)
    if not look or look.user_id != current.id:
        raise HTTPException(status_code=404, detail="作品不存在")
    # 软删除：社区里已发布的帖子仍会保留，只是不再出现在「我的作品」
    look.status = "deleted"
    db.commit()
    return {"ok": True, "look_id": look_id}


def _public_post_rows(db: Session, viewer: User | None):
    viewer_id = viewer.id if viewer else None
    comments = select(func.count(Comment.id)).where(
        Comment.post_id == Post.id, Comment.status == "published"
    ).correlate(Post).scalar_subquery()
    return (db.query(Post, User, Look, Like.id.label("like_id"), Favorite.id.label("favorite_id"),
                     comments.label("comments"))
            .select_from(Post)
            .join(User, User.id == Post.user_id)
            .join(Look, Look.id == Post.look_id)
            .outerjoin(Like, and_(Like.post_id == Post.id, Like.user_id == viewer_id))
            .outerjoin(Favorite, and_(Favorite.post_id == Post.id, Favorite.user_id == viewer_id))
            .filter(Post.status == "published", Post.visibility == "public"))


def _public_post_row(row):
    return post_public(row.Post, row.User, row.Look, liked=row.like_id is not None,
                       favorited=row.favorite_id is not None, comments=row.comments)


@router.get("/posts")
def list_posts(
    limit: int = Query(default=20, ge=1, le=50),
    viewer: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = (_public_post_rows(db, viewer)
            .order_by(Post.featured.desc(), Post.created_at.desc(), Post.id.desc()).limit(limit).all())
    return {"posts": [_public_post_row(row) for row in rows]}



@router.get("/posts/{post_id}")
def get_post(post_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post or post.status != "published" or post.visibility != "public":
        raise HTTPException(status_code=404, detail="作品不存在")
    comments = (
        db.query(Comment)
        .filter(Comment.post_id == post.id, Comment.status == "published")
        .order_by(Comment.created_at.asc())
        .all()
    )
    payload = _post_payload(db, post, viewer)
    payload["comments"] = [
        comment_public(comment, db.get(User, comment.user_id)) for comment in comments
    ]
    return payload


@router.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreateRequest,
    background: BackgroundTasks,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.look_id:
        look = db.get(Look, payload.look_id)
        if not look or look.user_id != current.id:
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
    db.add(post)
    db.commit()
    db.refresh(post)
    background.add_task(sync_posts, post.id)
    return _post_payload(db, post, current)


@router.get("/users/me/favorites")
def list_favorites(
    current: User = Depends(get_current_user), db: Session = Depends(get_db),
    limit: int = Query(30, ge=1, le=100), before: int | None = Query(None, ge=1),
):
    query = _public_post_rows(db, current).filter(Favorite.id.is_not(None))
    if before is not None:
        query = query.filter(Favorite.id < before)
    rows = query.order_by(Favorite.id.desc()).limit(limit + 1).all()
    return {
        "posts": [_public_post_row(row) for row in rows[:limit]],
        "next_cursor": rows[limit - 1].favorite_id if len(rows) > limit else None,
    }


def _change_reaction(
    db: Session, current: User, post_id: int, model: type[Like] | type[Favorite],
    count_field: str, active: bool | None,
) -> tuple[bool, int]:
    posts = db.query(Post).filter(Post.id == post_id, Post.status == "published", Post.visibility == "public")
    if db.get_bind().dialect.name == "sqlite":
        # SQLite ignores FOR UPDATE. Acquire its writer lock before reading either row.
        posts.update({Post.updated_at: Post.updated_at}, synchronize_session=False)
    post = posts.with_for_update().populate_existing().one_or_none()
    if post is None:
        raise HTTPException(status_code=404, detail="作品不存在")
    existing = db.query(model).filter_by(user_id=current.id, post_id=post.id).with_for_update().one_or_none()
    enabled = existing is None if active is None else active
    count = getattr(post, count_field)
    if enabled and existing is None:
        db.add(model(user_id=current.id, post_id=post.id))
        count += 1
    elif not enabled and existing is not None:
        db.delete(existing)
        count = max(0, count - 1)
    setattr(post, count_field, count)
    db.commit()
    return enabled, count


@router.post("/posts/{post_id}/like")
def toggle_like(
    post_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db), active: bool | None = None,
):
    liked, count = _change_reaction(db, current, post_id, Like, "like_count", active)
    return {"liked": liked, "like_count": count}


@router.post("/posts/{post_id}/favorite")
def toggle_favorite(
    post_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db), active: bool | None = None,
):
    favorited, count = _change_reaction(db, current, post_id, Favorite, "favorite_count", active)
    return {"favorited": favorited, "favorite_count": count}


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment(
    post_id: int,
    payload: CommentCreateRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(Post, post_id)
    if not post or post.status != "published":
        raise HTTPException(status_code=404, detail="作品不存在")
    comment = Comment(post_id=post.id, user_id=current.id, content=payload.content.strip())
    post.comment_count += 1
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment_public(comment, current)


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: dict,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from ..models import Report

    target_type = str(payload.get("target_type", "post"))
    target_id = int(payload.get("target_id", 0))
    reason = str(payload.get("reason", ""))[:500]
    if target_type not in ("post", "comment") or not target_id or not reason:
        raise HTTPException(status_code=422, detail="举报信息不完整")
    report = Report(reporter_user_id=current.id, target_type=target_type, target_id=target_id, reason=reason)
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": report.id, "status": report.status, "created_at": iso(report.created_at)}


@router.post("/tryon/jobs", status_code=status.HTTP_201_CREATED)
def create_tryon_job(
    payload: TryonJobRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current.generation_quota <= 0:
        raise HTTPException(status_code=429, detail="今日生成额度已用完")
    now = datetime.utcnow()
    job = TryonJob(
        user_id=current.id,
        hand_asset_url=payload.hand_asset_url,
        reference_asset_url=payload.reference_asset_url,
        look_snapshot=payload.look_snapshot,
        fidelity_settings=payload.fidelity_settings,
        status="succeeded",
        provider="demo",
        quota_charged=True,
        started_at=now,
        finished_at=now,
    )
    current.generation_quota -= 1
    db.add(job)
    db.commit()
    db.refresh(job)
    return {
        "id": job.id,
        "status": job.status,
        "provider": job.provider,
        "result_asset_url": job.result_asset_url,
        "remaining_quota": current.generation_quota,
        "created_at": iso(job.created_at),
        "note": "开发版本使用演示结果，生产环境应由图像生成 Worker 异步产出真实图片。",
    }


@router.get("/tryon/jobs")
def list_tryon_jobs(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = (
        db.query(TryonJob)
        .filter(TryonJob.user_id == current.id)
        .order_by(TryonJob.created_at.desc())
        .limit(30)
        .all()
    )
    return {
        "jobs": [
            {
                "id": job.id,
                "status": job.status,
                "provider": job.provider,
                "result_asset_url": job.result_asset_url,
                "look_snapshot": job.look_snapshot,
                "created_at": iso(job.created_at),
            }
            for job in jobs
        ],
        "remaining_quota": current.generation_quota,
    }
