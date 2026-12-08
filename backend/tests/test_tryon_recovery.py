import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from fastapi import BackgroundTasks, HTTPException
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import Base
from app.membership_service import refund_tryon_quota
from app.models import Look, TryonJob, User
from app.routers import ai_tryon
from app.schemas import AiTryonCreateRequest


class TryonRecoveryTests(TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.sessions = sessionmaker(bind=engine)
        self.db = self.enterContext(self.sessions())
        self.folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(vars(settings), {"media_root": self.folder, "jimeng_api_key": "fixture-key"}))
        self.user = User(nickname="甲语用户", handle="@tryon", generation_quota=1)
        self.other = User(nickname="其他用户", handle="@other", generation_quota=1)
        self.db.add_all([self.user, self.other])
        self.db.commit()
        with BytesIO() as data:
            Image.new("RGB", (20, 20), "pink").save(data, format="PNG")
            self.photo = "data:image/png;base64," + base64.b64encode(data.getvalue()).decode()

    def submit(self, request_key="attempt-20261208-original", user=None):
        tasks = BackgroundTasks()
        response = ai_tryon.create_ai_tryon_job(
            AiTryonCreateRequest(
                hand_image=self.photo, reference_image=self.photo,
                look_snapshot={"name": "裸粉猫眼"}, request_key=request_key,
            ),
            tasks, user or self.user, self.db,
        )
        return response, tasks

    def test_network_replay_keeps_one_task_and_one_quota_charge(self):
        created, first_tasks = self.submit()
        repeated, repeated_tasks = self.submit()
        self.assertEqual(repeated["id"], created["id"])
        self.assertEqual(repeated["remaining_quota"], 0)
        self.assertEqual(len(first_tasks.tasks), 1)
        self.assertEqual(len(repeated_tasks.tasks), 0)
        self.assertEqual(self.db.query(TryonJob).count(), 1)
        other, _ = self.submit(user=self.other)
        self.assertNotEqual(other["id"], created["id"])

    def test_concurrent_replay_claims_only_one_job(self):
        engine = create_engine(f"sqlite:///{Path(self.folder, 'concurrent.db').as_posix()}")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine, autoflush=False)
        with sessions.begin() as db:
            user = User(nickname="并发验证", handle="@concurrent", generation_quota=1)
            db.add(user)
            db.flush()
            user_id = user.id
        barrier = Barrier(2)

        def submit():
            with sessions() as db:
                user = db.get(User, user_id)
                tasks = BackgroundTasks()
                barrier.wait(timeout=5)
                job = ai_tryon.create_ai_tryon_job(
                    AiTryonCreateRequest(
                        hand_image=self.photo, reference_image=self.photo, request_key="same-attempt-20261208",
                    ),
                    tasks, user, db,
                )
                return job["id"], len(tasks.tasks)

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            first, second = [future.result(timeout=10) for future in futures]
        self.assertEqual(first[0], second[0])
        self.assertEqual(first[1] + second[1], 1)
        with sessions() as db:
            self.assertEqual(db.query(TryonJob).count(), 1)
            self.assertEqual(db.get(User, user_id).generation_quota, 0)

    def test_history_reopens_job_and_save_is_idempotent(self):
        created, _ = self.submit()
        job = self.db.get(TryonJob, created["id"])
        job.status = "processing"
        self.db.commit()
        self.db.add(TryonJob(user_id=self.user.id, provider="demo", status="succeeded"))
        self.db.commit()
        with self.sessions() as resumed:
            own = resumed.get(User, self.user.id)
            other = resumed.get(User, self.other.id)
            history = ai_tryon.list_ai_tryon_jobs(own, resumed)["jobs"]
            self.assertEqual([row["id"] for row in history], [job.id])
            self.assertEqual(history[0]["title"], "裸粉猫眼")
            self.assertEqual(history[0]["status"], "processing")
            self.assertFalse(ai_tryon.list_ai_tryon_jobs(other, resumed)["jobs"])
            with self.assertRaises(HTTPException) as hidden:
                ai_tryon.get_ai_tryon_job(job.id, other, resumed)
            self.assertEqual(hidden.exception.status_code, 404)
            with self.assertRaises(HTTPException) as unfinished:
                ai_tryon.save_ai_tryon_result(job.id, own, resumed)
            self.assertEqual(unfinished.exception.status_code, 409)
        job.status = "succeeded"
        job.result_asset_url = "/media/ai-tryon/results/job1.png"
        self.db.commit()
        first_save = ai_tryon.save_ai_tryon_result(job.id, self.user, self.db)
        self.db.get(Look, first_save["look_id"]).cover_url = "http://old.example/media/ai-tryon/results/job1.png"
        self.db.commit()
        with self.sessions() as resumed:
            own = resumed.get(User, self.user.id)
            details = ai_tryon.get_ai_tryon_job(job.id, own, resumed)
            self.assertEqual(details["saved_look_id"], first_save["look_id"])
            repeated = ai_tryon.save_ai_tryon_result(job.id, own, resumed)
            self.assertEqual(repeated["look_id"], first_save["look_id"])
            self.assertEqual(resumed.query(Look).count(), 1)

    def test_failed_job_retries_from_stored_images_once(self):
        created, _ = self.submit()
        job = self.db.get(TryonJob, created["id"])
        job.status = "failed"
        refund_tryon_quota(self.db, job)
        self.db.commit()
        tasks = BackgroundTasks()
        retry = ai_tryon.retry_ai_tryon_job(job.id, tasks, self.user, self.db)
        repeated_tasks = BackgroundTasks()
        repeated = ai_tryon.retry_ai_tryon_job(job.id, repeated_tasks, self.user, self.db)
        new_job = self.db.get(TryonJob, retry["id"])
        self.assertNotEqual(new_job.id, job.id)
        self.assertEqual(new_job.hand_asset_url, job.hand_asset_url)
        self.assertEqual(new_job.reference_asset_url, job.reference_asset_url)
        self.assertEqual(retry["id"], repeated["id"])
        self.assertEqual(retry["remaining_quota"], 0)
        self.assertEqual(len(tasks.tasks), 1)
        self.assertEqual(len(repeated_tasks.tasks), 0)
        self.assertEqual(self.db.query(TryonJob).count(), 2)
