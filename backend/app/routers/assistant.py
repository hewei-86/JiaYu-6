from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..assistant_service import create_reply
from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..models import AssistantMessage, AssistantThread, User
from ..schemas import AssistantMessageRequest
from ..serializers import iso

router = APIRouter(prefix=settings.api_prefix, tags=["assistant"])


def _message_payload(message: AssistantMessage) -> dict:
    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "cards": message.cards or [],
        "sources": message.sources or [],
        "created_at": iso(message.created_at),
    }


@router.get("/assistant/threads")
def list_threads(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    threads = (
        db.query(AssistantThread)
        .filter(AssistantThread.user_id == current.id, AssistantThread.status == "active")
        .order_by(AssistantThread.updated_at.desc())
        .limit(30)
        .all()
    )
    payload = []
    for thread in threads:
        count = db.query(func.count(AssistantMessage.id)).filter(AssistantMessage.thread_id == thread.id).scalar() or 0
        payload.append(
            {
                "id": thread.id,
                "title": thread.title,
                "message_count": int(count),
                "created_at": iso(thread.created_at),
                "updated_at": iso(thread.updated_at),
            }
        )
    deleted = db.query(AssistantThread.id).filter(
        AssistantThread.user_id == current.id, AssistantThread.status == "deleted",
    ).all()
    return {"threads": payload, "deleted_thread_ids": [thread_id for (thread_id,) in deleted]}


@router.post("/assistant/threads", status_code=status.HTTP_201_CREATED)
def create_thread(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    thread = AssistantThread(user_id=current.id, title="新的对话")
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return {
        "id": thread.id,
        "title": thread.title,
        "messages": [],
        "created_at": iso(thread.created_at),
    }


@router.get("/assistant/threads/{thread_id}")
def get_thread(thread_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db),
               before_id: int | None = None):
    thread = db.get(AssistantThread, thread_id)
    if not thread or thread.user_id != current.id or thread.status != "active":
        raise HTTPException(status_code=404, detail="对话不存在")
    messages = db.query(AssistantMessage).filter(AssistantMessage.thread_id == thread.id)
    if before_id is not None:
        messages = messages.filter(AssistantMessage.id < before_id)
    page = messages.order_by(AssistantMessage.id.desc()).limit(101).all()
    messages = page[:100][::-1]
    return {
        "id": thread.id,
        "title": thread.title,
        "created_at": iso(thread.created_at),
        "messages": [_message_payload(message) for message in messages],
        "next_before_id": messages[0].id if len(page) > 100 else None,
    }


@router.post("/assistant/threads/{thread_id}/messages")
def send_message(
    thread_id: int,
    payload: AssistantMessageRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    thread = db.get(AssistantThread, thread_id)
    if not thread or thread.user_id != current.id or thread.status != "active":
        raise HTTPException(status_code=404, detail="对话不存在")
    return {"thread_id": thread_id, **create_reply(db, thread, payload)}


@router.delete("/assistant/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_thread(thread_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    thread = db.get(AssistantThread, thread_id)
    if not thread or thread.user_id != current.id:
        raise HTTPException(status_code=404, detail="对话不存在")
    thread.status = "deleted"
    db.commit()
    return None
