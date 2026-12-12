from datetime import timedelta
from hashlib import sha256
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, update

from .clock import db_now
from .models import AssistantRequest as Ticket, AssistantThread


def claim(db, thread_id, user_id, body):
    key = body.client_msg_id or uuid4().hex
    digest = sha256(body.content.strip().encode()).hexdigest()
    # Serialize only the reservation, never the external model call.
    locked = db.execute(update(AssistantThread).where(
        AssistantThread.id == thread_id, AssistantThread.user_id == user_id,
        AssistantThread.status == 'active').values(updated_at=AssistantThread.updated_at))
    if not locked.rowcount:
        raise HTTPException(404, '对话不存在')
    ticket = db.get(Ticket,(thread_id,key),with_for_update=True,populate_existing=True)
    if ticket and ticket.digest != digest:
        raise HTTPException(409, '消息编号与原内容不一致')
    if ticket and ticket.status == 'done':
        return ticket
    last = db.scalar(select(Ticket).where(Ticket.thread_id==thread_id)
                     .order_by(Ticket.seq.desc()).limit(1).with_for_update())
    if last and last.status == 'processing':
        if last.started_at > db_now()-timedelta(minutes=3):
            raise HTTPException(409,'当前会话还有消息正在生成')
        last.status, last.failure = 'failed','expired'
    if ticket and last.seq != ticket.seq:
        raise HTTPException(409,'会话已有新消息，请刷新')
    if ticket:
        ticket.attempts += 1
    else:
        ticket = Ticket(thread_id=thread_id,client_msg_id=key,digest=digest,
                        seq=last.seq+1 if last else 1)
        db.add(ticket)
    ticket.model_request_id = uuid4().hex
    ticket.status, ticket.started_at = 'processing', db_now()
    db.flush()
    db.expunge(ticket)
    db.commit()
    return ticket


def finish(db, ticket, status, **values):
    result = db.execute(update(Ticket).where(
        Ticket.thread_id==ticket.thread_id,Ticket.client_msg_id==ticket.client_msg_id,
        Ticket.model_request_id==ticket.model_request_id,Ticket.status=='processing'
    ).values(status=status, **values))
    if not result.rowcount and status=='done':
        raise HTTPException(409,'请求已过期')
