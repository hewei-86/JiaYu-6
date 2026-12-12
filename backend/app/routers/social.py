from __future__ import annotations
from app.clock import db_now

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..models import Conversation, DirectMessage, Post, User
from ..schemas import ConversationCreateRequest, MessageCreateRequest
from ..serializers import iso, user_public

router = APIRouter(prefix=settings.api_prefix, tags=["social"])

PREVIEW_LIMIT = 60


def _peer_id(conversation: Conversation, me_id: int) -> int:
    return conversation.user_high_id if conversation.user_low_id == me_id else conversation.user_low_id


def _unread_count(db: Session, conversation_id: int, me_id: int) -> int:
    return int(
        db.query(func.count(DirectMessage.id))
        .filter(
            DirectMessage.conversation_id == conversation_id,
            DirectMessage.sender_id != me_id,
            DirectMessage.read_at.is_(None),
        )
        .scalar()
        or 0
    )


def _message_public(db: Session, message: DirectMessage, me_id: int) -> dict:
    post_payload = None
    if message.kind == "post" and message.post_id:
        post = db.get(Post, message.post_id)
        if post and post.status == "published":
            look = post.look_id
            post_payload = {
                "id": post.id,
                "title": post.title,
                "cover_url": post.cover_url,
                "images": post.images or ([post.cover_url] if post.cover_url else []),
                "look_id": look,
            }
    return {
        "id": message.id,
        "conversation_id": message.conversation_id,
        "sender_id": message.sender_id,
        "kind": message.kind,
        "content": message.content,
        "post": post_payload,
        "mine": message.sender_id == me_id,
        "created_at": iso(message.created_at),
    }


def _conversation_public(db: Session, conversation: Conversation, me_id: int) -> dict:
    peer = db.get(User, _peer_id(conversation, me_id))
    return {
        "id": conversation.id,
        "peer": user_public(peer) if peer else None,
        "last_message": conversation.last_message,
        "last_message_at": iso(conversation.last_message_at),
        "unread_count": _unread_count(db, conversation.id, me_id),
    }


def _conversation_or_404(db: Session, conversation_id: int, me_id: int) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if not conversation or me_id not in (conversation.user_low_id, conversation.user_high_id):
        raise HTTPException(status_code=404, detail="会话不存在")
    return conversation


@router.get("/conversations")
def list_conversations(
    offset: int = 0, limit: int = 20,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    has_message = (
        db.query(DirectMessage.id)
        .filter(DirectMessage.conversation_id == Conversation.id)
        .exists()
    )
    rows = (
        db.query(Conversation)
        .filter(or_(Conversation.user_low_id == current.id, Conversation.user_high_id == current.id))
        # 只进过私信页、还没说过话的空会话不进消息列表
        .filter(has_message)
        .order_by(Conversation.last_message_at.desc(),Conversation.id.desc()).offset(max(0,offset)).limit(max(1,min(limit,100)))
        .all()
    )
    peers = {u.id:user_public(u) for u in db.query(User).filter(User.id.in_([_peer_id(c,current.id) for c in rows]))}
    unread = dict(db.query(DirectMessage.conversation_id,func.count(DirectMessage.id)).filter(
        DirectMessage.conversation_id.in_([c.id for c in rows]),DirectMessage.sender_id!=current.id,
        DirectMessage.read_at.is_(None)).group_by(DirectMessage.conversation_id).all())
    return {
        "conversations": [dict(id=c.id,peer=peers.get(_peer_id(c,current.id)),last_message=c.last_message,
                               last_message_at=iso(c.last_message_at),unread_count=unread.get(c.id,0)) for c in rows],
        "unread_total": int(
            db.query(func.count(DirectMessage.id))
            .join(Conversation, Conversation.id == DirectMessage.conversation_id)
            .filter(
                or_(Conversation.user_low_id == current.id, Conversation.user_high_id == current.id),
                DirectMessage.sender_id != current.id,
                DirectMessage.read_at.is_(None),
            )
            .scalar()
            or 0
        ),
    }


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def open_conversation(
    payload: ConversationCreateRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.peer_id == current.id:
        raise HTTPException(status_code=400, detail="不能和自己对话")
    peer = db.get(User, payload.peer_id)
    if not peer or peer.status != "active":
        raise HTTPException(status_code=404, detail="用户不存在")
    low, high = sorted((current.id, payload.peer_id))
    conversation = (
        db.query(Conversation)
        .filter(Conversation.user_low_id == low, Conversation.user_high_id == high)
        .first()
    )
    if not conversation:
        conversation = Conversation(user_low_id=low, user_high_id=high, last_message="", last_message_at=db_now())
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    return _conversation_public(db, conversation, current.id)


@router.get("/conversations/{conversation_id}/messages")
def list_messages(
    conversation_id: int,
    after_id: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = _conversation_or_404(db, conversation_id, current.id)
    query = db.query(DirectMessage).filter(DirectMessage.conversation_id == conversation.id)
    if after_id:
        query = query.filter(DirectMessage.id > after_id)
        rows = query.order_by(DirectMessage.id.asc()).limit(limit).all()
    else:
        rows = query.order_by(DirectMessage.id.desc()).limit(limit).all()
        rows.reverse()
    return {
        "conversation": _conversation_public(db, conversation, current.id),
        "messages": [_message_public(db, item, current.id) for item in rows],
    }


@router.post("/conversations/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
def send_message(
    conversation_id: int,
    payload: MessageCreateRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = _conversation_or_404(db, conversation_id, current.id)
    content = payload.content.strip()
    kind = payload.kind
    post_id = payload.post_id if kind == "post" else None
    if kind == "post":
        if not post_id:
            raise HTTPException(status_code=400, detail="缺少作品")
        post = db.get(Post, post_id)
        if not post or post.status != "published":
            raise HTTPException(status_code=404, detail="作品不存在")
        preview = f"[作品] {post.title}"
    else:
        if not content:
            raise HTTPException(status_code=400, detail="消息不能为空")
        preview = content[:PREVIEW_LIMIT]
    message = DirectMessage(
        conversation_id=conversation.id,
        sender_id=current.id,
        kind=kind,
        content=content,
        post_id=post_id,
    )
    db.add(message)
    conversation.last_message = preview
    conversation.last_message_at = db_now()
    db.commit()
    db.refresh(message)
    return _message_public(db, message, current.id)


@router.post("/conversations/{conversation_id}/read")
def mark_read(
    conversation_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    through_id: int | None = None,
):
    conversation = _conversation_or_404(db, conversation_id, current.id)
    now = db_now()
    unread = db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conversation.id,
        DirectMessage.sender_id != current.id,
        DirectMessage.read_at.is_(None),
    )
    if through_id is not None:
        unread = unread.filter(DirectMessage.id <= through_id)
    count = unread.update({DirectMessage.read_at: now}, synchronize_session=False)
    db.commit()
    return {"ok": True, "read": count, "remaining": _unread_count(db, conversation.id, current.id)}
