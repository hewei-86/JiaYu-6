from datetime import timedelta
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db import Base
from app.clock import db_now
from app.models import AssistantThread, AssistantMessage, SmsChallenge
from cleanup_data import cleanup


class Retention(unittest.TestCase):
    def test_preview_and_cleanup(self):
        engine=create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        old=db_now()-timedelta(days=40)
        with Session(engine) as db:
            for i,status in enumerate(["active","deleted","deleted"],1):
                db.add(AssistantThread(id=i,user_id=1,status=status,updated_at=old if i!=3 else db_now()))
                db.add(AssistantMessage(thread_id=i,role="user",content="example"))
            db.add(SmsChallenge(phone="123",nonce="a",digest="b",sent_at=old,expires_at=old,attempts=0,ready=False))
            db.commit()
            self.assertEqual(cleanup(db)["deleted_threads"],1)
            self.assertEqual(cleanup(db,True)["challenges"],1)
            self.assertEqual(cleanup(db)["deleted_threads"],0)
            self.assertEqual(db.query(AssistantMessage).count(),2)
            self.assertEqual(db.get(AssistantThread,2).updated_at,old)
            self.assertEqual(db.get(AssistantThread,2).title,"")
