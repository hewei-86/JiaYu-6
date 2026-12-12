"""Operator-only retention. Preview by default. No accounts, billing or active conversations."""
import argparse
from datetime import timedelta
from sqlalchemy import delete, select, update
from app.clock import db_now
from app.db import SessionLocal
from app.models import SmsChallenge, AssistantThread, AssistantRequest, AssistantMessage


def cleanup(db, apply=False):
    now = db_now()
    cutoff = now - timedelta(days=30)
    sms_cutoff = now - timedelta(days=1)
    sms = select(SmsChallenge.phone).where(SmsChallenge.expires_at < sms_cutoff).limit(200)
    threads = select(AssistantThread.id).where(
        AssistantThread.status=="deleted", AssistantThread.updated_at < cutoff,
        (AssistantThread.title != "") |
        select(AssistantMessage.id).where(AssistantMessage.thread_id == AssistantThread.id).exists() |
        select(AssistantRequest.thread_id).where(AssistantRequest.thread_id == AssistantThread.id).exists()
    ).order_by(AssistantThread.id).limit(50)
    with db.begin():
        expired = db.scalars(sms.with_for_update() if apply else sms).all()
        ids = db.scalars(threads.with_for_update() if apply else threads).all()
        if apply:
            if expired:
                db.execute(delete(SmsChallenge).where(SmsChallenge.phone.in_(expired), SmsChallenge.expires_at < sms_cutoff))
            if ids:
                for model in (AssistantRequest, AssistantMessage):
                    db.execute(delete(model).where(model.thread_id.in_(ids)))
                # Retain the tombstone and original cursor for offline devices.
                db.execute(update(AssistantThread).where(AssistantThread.id.in_(ids)).values(
                    title="", updated_at=AssistantThread.updated_at))
    return dict(applied=apply, challenges=len(expired), deleted_threads=len(ids))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    options=parser.parse_args()
    with SessionLocal() as db:
        print(cleanup(db,options.apply))
