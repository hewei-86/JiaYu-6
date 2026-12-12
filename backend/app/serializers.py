from __future__ import annotations

from datetime import datetime

from .models import AuditLog, Comment, Look, Post, User


AVATAR_TONES = ["#A87565", "#6E7B83", "#705448", "#7A846D", "#71343E", "#B97D77", "#9A795C", "#9B6C56"]


def iso(value: datetime | None) -> str | None:
    from .clock import iso_utc
    return iso_utc(value)


def user_public(user: User) -> dict:
    tone = AVATAR_TONES[user.id % len(AVATAR_TONES)]
    return {
        "id": user.id,
        "nickname": user.nickname,
        "handle": user.handle,
        "initial": (user.nickname or "?")[0],
        "tone": tone,
        "bio": user.bio,
        "avatar_url": user.avatar_url,
        "created_at": iso(user.created_at),
    }


def look_public(look: Look, *, summary=False) -> dict:
    return {
        "id": look.id,
        "version": getattr(look, "version", None) or 1,
        "user_id": look.user_id,
        "name": look.name,
        "subtitle": look.subtitle,
        "shape": look.shape,
        **({} if summary else {"nails": look.nails}),
        "cover_url": look.cover_url,
        "status": look.status,
        "source": look.source,
        "created_at": iso(look.created_at),
        "updated_at": iso(look.updated_at),
    }


def post_public(post: Post, user: User, look: Look, *, liked: bool, favorited: bool, comments: int) -> dict:
    return {
        "id": post.id,
        "title": post.title,
        "caption": post.caption,
        "tags": post.tags or [],
        "status": post.status,
        "visibility": post.visibility,
        "featured": post.featured,
        "cover_url": post.cover_url,
        "images": post.images or ([post.cover_url] if post.cover_url else []),
        "like_count": post.like_count,
        "comment_count": comments,
        "favorite_count": post.favorite_count,
        "liked": liked,
        "favorited": favorited,
        "author": user_public(user),
        "look": look_public(look),
        "created_at": iso(post.created_at),
    }


def comment_public(comment: Comment, user: User) -> dict:
    return {
        "id": comment.id,
        "post_id": comment.post_id,
        "content": comment.content,
        "status": comment.status,
        "author": user_public(user),
        "created_at": iso(comment.created_at),
    }


def audit_public(log: AuditLog) -> dict:
    return {
        "id": log.id,
        "admin_id": log.admin_id,
        "action": log.action,
        "target_type": log.target_type,
        "target_id": log.target_id,
        "before": log.before_json,
        "after": log.after_json,
        "ip": log.ip,
        "user_agent": log.user_agent,
        "created_at": iso(log.created_at),
    }
