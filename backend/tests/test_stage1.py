import unittest
from sqlalchemy import create_engine, inspect
from alembic.config import Config
from alembic import command
from app.redaction import redact
from app.clock import db_now, iso_utc, now_utc

class StageTests(unittest.TestCase):
    def test_upgrade(self):
        engine = create_engine('sqlite://')
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            cfg = Config('alembic.ini')
            cfg.attributes['connection'] = conn
            command.upgrade(cfg, 's100')
            conn.exec_driver_sql("INSERT INTO looks (id,user_id,name,subtitle,shape,nails,status,source,created_at,updated_at) VALUES (1,1,'legacy','','almond','{}','draft','user',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)")
            command.upgrade(cfg, 'head')
            self.assertEqual(conn.exec_driver_sql('SELECT version FROM looks').scalar(),1)
            conn.exec_driver_sql('UPDATE looks SET version=7')
            command.downgrade(cfg, 'base')
            self.assertTrue(inspect(conn).has_table('looks'))
            command.upgrade(cfg, 'head')
            self.assertEqual(conn.exec_driver_sql('SELECT version FROM looks').scalar(),7)

    def test_clock_and_logs(self):
        self.assertTrue(iso_utc(db_now()).endswith('Z'))
        self.assertTrue(iso_utc(now_utc()).endswith('Z'))
        self.assertNotIn('dummy', redact('Authorization: Bearer dummy password=dummy'))

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from app.db import Base
from app.models import User, TryonJob, Look, AuditLog
from app.routers.user import create_tryon_job
from app.routers.ai_tryon import _submit_job
from app.membership_service import refund_tryon_quota
from app.config import settings
from unittest.mock import patch


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine('sqlite://')
        Base.metadata.create_all(engine)
        self.addCleanup(engine.dispose)
        self.db = Session(engine, expire_on_commit=False)
        self.addCleanup(self.db.close)
        self.user = User(handle='fixture', nickname='test', generation_quota=3)
        self.db.add(self.user)
        self.db.commit()

    def test_quota(self):
        with patch.object(settings, 'environment','production'), self.assertRaises(HTTPException) as error:
            create_tryon_job(None,self.user,self.db)
        self.assertEqual(error.exception.status_code,410)
        job = TryonJob(user_id=self.user.id, provider='jimeng',status='submitted')
        for item in (job,TryonJob()):
            _submit_job(self.db,self.user,item,BackgroundTasks(),'fixture')
        self.assertEqual(self.user.generation_quota,2)
        for _ in range(2):
            refund_tryon_quota(self.db,job)
            self.db.commit()
        self.db.refresh(self.user)
        self.assertEqual(self.user.generation_quota,3)

    def test_adjustment(self):
        from app.routers.admin import patch_user
        from app.schemas import AdminUserPatch
        from starlette.requests import Request
        from types import SimpleNamespace
        with self.assertRaises(ValueError):
            AdminUserPatch(generation_quota=None)
        def apply(**params):
            return patch_user(self.user.id,AdminUserPatch(reason='test',**params),
                              Request({'type':'http','headers':[]}),SimpleNamespace(id=2),self.db)
        _submit_job(self.db,self.user,TryonJob(user_id=self.user.id,provider='jimeng',status='submitted'),BackgroundTasks(),'one')
        with self.assertRaises(HTTPException) as conflict:
            apply(generation_quota=8,expected_quota=3)
        self.assertEqual(conflict.exception.status_code,409)
        self.db.rollback()
        apply(operation='add',generation_quota=4)
        log=self.db.query(AuditLog).one()
        self.assertEqual((log.admin_id,log.before_json['generation_quota'],log.after_json['generation_quota'],log.after_json['reason']),(2,2,6,'test'))
        apply(operation='subtract',generation_quota=3)
        self.assertEqual(self.user.generation_quota,3)

    def test_conflicting_writes(self):
        from app.routers.user import update_look
        from app.schemas import LookCreateRequest
        look=Look(user_id=self.user.id,name='old')
        self.db.add(look)
        self.db.commit()
        def save(name):
            return update_look(look.id,LookCreateRequest(name=name,version=1),BackgroundTasks(),self.user,self.db)
        self.assertEqual(save('first')['version'],2)
        with self.assertRaises(HTTPException) as err:
            save('second')
        self.assertEqual(err.exception.status_code,409)
        self.assertEqual(look.name,'first')

    def test_message_replay(self):
        from app.models import AssistantThread, AssistantMessage, AssistantRequest
        from app.schemas import AssistantMessageRequest
        from app.routers.assistant import send_message
        from app.assistant_requests import claim, finish
        thread = AssistantThread(user_id=self.user.id)
        self.db.add(thread)
        self.db.commit()
        body=AssistantMessageRequest(content='你好',client_msg_id='same')
        with patch('app.assistant_service._qwen_reply',return_value='hi') as model:
            first=send_message(thread.id,body,self.user,self.db)
            retry=send_message(thread.id,body,self.user,self.db)
            self.assertEqual(first,retry)
            self.assertEqual(model.call_count,1)
            self.assertEqual(self.db.query(AssistantMessage).count(),2)
            body.client_msg_id='next'
            ticket=claim(self.db,thread.id,self.user.id,body)
            with self.assertRaises(HTTPException):
                send_message(thread.id,body,self.user,self.db)
            self.db.rollback()
            finish(self.db,ticket,'failed',failure='timeout')
            self.db.commit()
            self.assertEqual(send_message(thread.id,body,self.user,self.db)['seq'],2)
            self.assertEqual(self.db.get(AssistantRequest,(thread.id,'next')).attempts,2)

    def test_parallel_writers(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from tempfile import TemporaryDirectory
        from app.routers.user import update_look
        from app.schemas import LookCreateRequest, AdminUserPatch
        from app.membership_service import adjust_free_quota, charge_tryon_quota
        with TemporaryDirectory() as folder:
            engine=create_engine('sqlite:///'+folder+'/race.db')
            Base.metadata.create_all(engine)
            with Session(engine) as db:
                db.add(User(id=1,handle='fixture',nickname='test',generation_quota=3))
                db.add(Look(id=1,user_id=1,name='original'))
                db.commit()
            gate=Barrier(2)
            def run(action):
                with Session(engine) as db:
                    user=db.get(User,1)
                    gate.wait(timeout=5)
                    try:
                        if action=='adjust':
                            adjust_free_quota(db,user,AdminUserPatch(operation='add',generation_quota=4,reason='test'))
                        elif action=='consume':
                            charge_tryon_quota(db,user,TryonJob(user_id=1))
                        else:
                            update_look(1,LookCreateRequest(name=action,version=1),BackgroundTasks(),user,db)
                        db.commit()
                        return 200
                    except HTTPException as error:
                        db.rollback()
                        return error.status_code
            try:
                with ThreadPoolExecutor(2) as pool:
                    self.assertEqual(sorted(pool.map(run,['first','second'])),[200,409])
                    self.assertEqual(list(pool.map(run,['adjust','consume'])),[200,200])
                with Session(engine) as db:
                    self.assertEqual(db.get(User,1).generation_quota,6)
            finally:
                engine.dispose()
