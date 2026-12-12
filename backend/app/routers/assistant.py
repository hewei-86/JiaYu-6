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
def list_threads(current: User = Depends(get_current_user), db: Session = Depends(get_db),
                 cursor: str | None = None, deleted_after: str | None = None, limit:int=20, incremental:bool=False):
    from datetime import datetime
    from sqlalchemy import and_, or_
    def page(status,token,ascending=False):
        q=db.query(AssistantThread).filter_by(user_id=current.id,status=status)
        time, key = AssistantThread.updated_at, AssistantThread.id
        if token:
            try:
                stamp, raw=token.split('|')
                stamp, raw=datetime.fromisoformat(stamp),int(raw)
            except ValueError:
                raise HTTPException(422,'无效分页位置')
            q=q.filter(or_(time>stamp,and_(time==stamp,key>raw)) if ascending else
                       or_(time<stamp,and_(time==stamp,key<raw)))
        return q.order_by(time,key) if ascending else q.order_by(time.desc(),key.desc())

    def position(row):
        return f"{row.updated_at.isoformat()}|{row.id}"

    limit=max(1,min(limit,100))
    rows=page('active',cursor).limit(limit+1).all()
    threads=rows[:limit]
    counts=dict(db.query(AssistantMessage.thread_id,func.count(AssistantMessage.id)).filter(
        AssistantMessage.thread_id.in_([row.id for row in threads])).group_by(AssistantMessage.thread_id).all())
    payload = []
    for thread in threads:
        count = counts.get(thread.id,0)
        payload.append(
            {
                "id": thread.id,
                "title": thread.title,
                "message_count": int(count),
                "created_at": iso(thread.created_at),
                "updated_at": iso(thread.updated_at),
            }
        )
    deleted=page('deleted',deleted_after,True).limit(limit+1).all() if not cursor else []
    result={"threads":payload,"deleted_thread_ids":[r.id for r in deleted[:limit]]}
    if len(rows)>limit:
        result['next_cursor']=position(threads[-1])
    if incremental and deleted:
        result.update(deleted_cursor=position(deleted[:limit][-1]),more_deleted=len(deleted)>limit)
    return result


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
    if not payload.content.strip():
        raise HTTPException(422, "消息不能为空")
    return {"thread_id": thread_id, **create_reply(db, thread, payload)}


@router.delete("/assistant/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_thread(thread_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    thread = db.get(AssistantThread, thread_id)
    if not thread or thread.user_id != current.id:
        raise HTTPException(status_code=404, detail="对话不存在")
    thread.status = "deleted"
    db.commit()
    return None


@router.post("/assistant/threads/{thread_id}/messages/stream")
def stream_message(thread_id: int, payload: AssistantMessageRequest,
                   current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import anyio
    import json
    import logging
    from fastapi.responses import StreamingResponse
    from ..db import SessionLocal
    from ..assistant_service import stream_output

    user_id = current.id
    thread = db.get(AssistantThread, thread_id)
    if not thread or thread.user_id != user_id or thread.status != "active":
        raise HTTPException(404, "对话不存在")
    if not payload.client_msg_id or not payload.content.strip():
        raise HTTPException(422, "流式请求需要消息编号和内容")
    db.close()

    async def events():
        sender, receiver = anyio.create_memory_object_stream(32)

        def send(event):
            try:
                anyio.from_thread.run(sender.send, event)
            except (anyio.BrokenResourceError, anyio.ClosedResourceError):
                return False
            return True

        def generate():
            token = stream_output.set(lambda text: send({"delta":text}))
            try:
                with SessionLocal() as worker:
                    answer = send_message(thread_id, payload, worker.get(User,user_id), worker)
                send({"result":answer})
            except HTTPException as exc:
                send({"error":exc.status_code})
            except Exception as exc:
                logging.getLogger(__name__).error("advisor stream failed %s",type(exc).__name__)
                send({"error":503})
            finally:
                stream_output.reset(token)

        async def produce():
            async with sender:
                await anyio.to_thread.run_sync(generate)

        async with anyio.create_task_group() as group:
            group.start_soon(produce)
            async with receiver:
                async for event in receiver:
                    yield json.dumps(event, ensure_ascii=False) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson",
                             headers={"Cache-Control":"no-store", "X-Accel-Buffering":"no"})
