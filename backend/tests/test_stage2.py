import unittest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from app.db import Base
from app.models import User, AssistantThread, AssistantMessage
from app.salon_models import Merchant, Consultation
from app.routers.salon_business import list_consultations
from app.routers.assistant import list_threads


class Pages(unittest.TestCase):
    def test_bounded_queries(self):
        engine=create_engine('sqlite://')
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine,expire_on_commit=False) as db:
            user=User(id=1,nickname='test',handle='fixture')
            db.add_all([user,Merchant(id=1,owner_id=2,kind='studio',area='a',name='b')])
            for i in range(1,26):
                db.add_all([Consultation(customer_id=1,merchant_id=1,request_key=str(i)),
                            AssistantThread(id=i,user_id=1),
                            AssistantMessage(thread_id=i,role='user',content='example')])
            db.commit()
            sql=[]
            event.listen(engine,'before_cursor_execute',lambda *args:sql.append(args[2]))
            rows=list_consultations(user,db)
            self.assertLessEqual(len(sql),5)
            self.assertEqual(len(rows),20)
            self.assertEqual(len(list_consultations(user,db,offset=20)),5)
            sql.clear()
            page=list_threads(user,db)
            self.assertLessEqual(len(sql),4)
            self.assertEqual(len(page['threads']),20)
            self.assertEqual(page['threads'][0]['message_count'],1)
            more=list_threads(user,db,cursor=page['next_cursor'])
            self.assertEqual(len({r['id'] for r in page['threads']+more['threads']}),25)

    def test_outbox_recovery(self):
        from unittest.mock import Mock,patch
        from app import community_index as index
        from app.models import IndexTask, Post, CommunityIndexPoint
        from app.clock import db_now
        import httpx
        engine=create_engine('sqlite://')
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            index.enqueue(db,8)
            db.rollback()
            self.assertEqual(db.query(IndexTask).count(),0)
            index.enqueue(db,9)
            db.commit()
        with Session(engine) as db:
            client=Mock()
            with patch.object(index,'_sync_batch',side_effect=httpx.ConnectError('offline')):
                index.consume_one(db,client)
            task=db.query(IndexTask).one()
            self.assertEqual(task.attempts,1)
            self.assertGreater(task.due,db_now())
            task.due=db_now()
            db.add(Post(id=9,user_id=1,look_id=1,title='hidden',status='deleted'))
            db.add(CommunityIndexPoint(post_id=9,collection=index._collection_name(),point_id='obsolete'))
            db.commit()
            index.consume_one(db,client)
            self.assertEqual(db.query(IndexTask).count(),0)
            self.assertIn('obsolete',client.post.call_args.kwargs['json']['points'])
            self.assertEqual(db.query(CommunityIndexPoint).count(),0)

    def test_deadline_and_slot(self):
        from app import ai_tryon_service as jobs, community_index as index
        from app.budget import budget
        from unittest.mock import patch
        with patch.object(index,'enabled',return_value=True),budget(0):
            self.assertEqual(index.semantic_points('pink'),[])
        with jobs.slots,jobs.slots,patch.object(jobs,'_process_job') as process:
            jobs.run_ai_tryon_job(123)
            process.assert_not_called()
            from app.routers.ai_tryon import _job_view, TryonJob
            self.assertTrue(_job_view(TryonJob(id=123,status="submitted"))["queued"])
            self.assertFalse(_job_view(TryonJob(id=123,status="processing"))["queued"])

    def test_size_limit(self):
        from app import ai_tryon_service as jobs
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import httpx
        with TemporaryDirectory() as temp, patch.object(jobs,'_media_root',return_value=Path(temp)),patch.object(jobs,'MAX_IMAGE_BYTES',8):
            with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,stream=httpx.ByteStream(b'x'*20)))) as client:
                with self.assertRaises(jobs.JimengError) as error:
                    jobs._download_result(client,'https://fixture.test/image','job',None)
                self.assertEqual(error.exception.code,'output_too_large')
                self.assertFalse(list(Path(temp).rglob('*.part')))
