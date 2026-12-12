import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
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

from app import ai_tryon_service as service
from app.config import settings
from app.db import Base
from app.membership_service import refund_tryon_quota
from app.models import Look, Post, PostDraft, TryonDiagnostics, TryonHeartbeat, TryonJob, User
from app.routers import ai_tryon, post_drafts
from app.schemas import AiTryonCreateRequest, AiTryonPublishRequest, PostDraftRequest, TryonDraftRequest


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

    def test_restart_recovers_submitted_and_fences_expired_provider_response(self):
        created, _ = self.submit()
        job_id = created["id"]
        def delayed_result(client, payload, prompt, instructions, job, hand, record_attempt):
            record_attempt(1)
            with self.sessions.begin() as db:
                db.get(TryonHeartbeat, job_id).renewed_at = service.utcnow() - timedelta(hours=1)
            service.recover_ai_tryon_jobs()
            with self.assertRaises(service.JimengError):
                record_attempt(2)
            return {"provider_id": "late-response", "result_url": "/media/late.png"}

        with patch.object(service, "SessionLocal", self.sessions), patch.object(
            service, "_generate_fitting", side_effect=delayed_result,
        ) as provider:
            service.recover_ai_tryon_jobs()
            service.recover_ai_tryon_jobs()
            service.run_ai_tryon_job(job_id)
        self.db.expire_all()
        job = self.db.get(TryonJob, job_id)
        self.assertEqual(provider.call_count, 1)
        self.assertEqual(job.status, "failed")
        self.assertIsNone(job.result_asset_url)
        self.assertEqual(self.user.generation_quota, 1)
        self.assertEqual(self.db.get(TryonDiagnostics, job_id).failure_code, "worker_timeout")

    def test_recovery_preserves_fresh_processing_and_completes_submitted(self):
        first, _ = self.submit()
        second, _ = self.submit(user=self.other)
        active = self.db.get(TryonJob, first["id"])
        active.status, active.started_at = "processing", service.utcnow() - timedelta(hours=1)
        self.db.add(TryonHeartbeat(job_id=active.id, renewed_at=active.started_at))
        self.db.commit()
        with patch.object(service, "SessionLocal", self.sessions), patch.object(
            service, "_generate_fitting", return_value={"provider_id": "mock", "result_url": "/media/mock.png"},
        ) as provider:
            self.assertTrue(service._renew_heartbeat(active.id))
            service.recover_ai_tryon_jobs()
            service.recover_ai_tryon_jobs()
        self.db.expire_all()
        self.assertEqual(provider.call_count, 1)
        self.assertEqual(active.status, "processing")
        self.assertEqual(self.db.get(TryonJob, second["id"]).status, "succeeded")

    def successful_job(self):
        created, _ = self.submit()
        job = self.db.get(TryonJob, created["id"])
        job.status, job.result_asset_url = "succeeded", "/media/ai-tryon/results/generated.png"
        self.db.commit()
        return job

    def test_direct_publication_replays_only_same_intent(self):
        job = self.successful_job()
        def publish(key=None):
            tasks = BackgroundTasks()
            result = ai_tryon.publish_ai_tryon_result(job.id, AiTryonPublishRequest(request_key=key),
                                                     tasks, self.user, self.db)
            return result["post"]["id"], len(tasks.tasks)
        first, scheduled = publish("first")
        self.assertEqual(scheduled, 1)
        self.assertEqual(publish("first"), (first, 0))
        self.assertNotEqual(publish("second")[0], first)
        legacy, _ = publish()
        self.assertEqual(publish(), (legacy, 0))
        self.assertEqual(self.db.query(Look).count(), 3)
        self.assertEqual(self.db.query(Post).count(), 3)

    def test_draft_replay_after_consumption_cannot_consume_a_new_draft(self):
        job = self.successful_job()
        def draft():
            return ai_tryon.save_ai_tryon_draft(job.id, TryonDraftRequest(), self.user, self.db)["draft"]
        def publish(d, user):
            tasks = BackgroundTasks()
            result = post_drafts.publish_post_draft(d["id"], tasks, user, self.db,
                post_drafts.DraftPublishRequest(ai_job_id=job.id, request_key=d["publish_key"],
                    changes=PostDraftRequest(title="已编辑", images=[job.result_asset_url])))
            return result["post"]["id"], len(tasks.tasks)

        first = draft()
        post_id, scheduled = publish(first, self.user)
        self.assertEqual(scheduled, 1)
        self.assertEqual(self.db.get(Post, post_id).title, "已编辑")
        self.assertEqual(publish(first, self.user), (post_id, 0))
        with self.assertRaises(HTTPException):
            publish(first, self.other)
        self.db.rollback()
        next_draft = draft()
        self.assertNotEqual(first["publish_key"], next_draft["publish_key"])
        self.assertEqual(publish(first, self.user), (post_id, 0))
        self.assertEqual(self.db.query(PostDraft).count(), 1)
        self.assertNotEqual(publish(next_draft, self.user)[0], post_id)
        self.assertEqual(self.db.query(Post).count(), 2)

    def test_concurrent_publications_create_one_post_and_one_index_task(self):
        engine = create_engine(f"sqlite:///{Path(self.folder, 'publish.db').as_posix()}")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine, autoflush=False)
        with sessions.begin() as db:
            user = User(nickname="验证", handle="@publish")
            db.add(user)
            db.flush()
            job = TryonJob(user_id=user.id, status="succeeded", result_asset_url="/media/job.png")
            db.add(job)
            db.flush()
            user_id, job_id = user.id, job.id
        barrier = Barrier(2)

        def publish():
            with sessions() as db:
                user = db.get(User, user_id)
                tasks = BackgroundTasks()
                barrier.wait(timeout=5)
                reply = ai_tryon.publish_ai_tryon_result(job_id, AiTryonPublishRequest(request_key="same"),
                                                        tasks, user, db)
                return reply["post"]["id"], len(tasks.tasks)
        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = [f.result(timeout=10) for f in [pool.submit(publish), pool.submit(publish)]]
        self.assertEqual(left[0], right[0])
        self.assertEqual(left[1] + right[1], 1)
        with sessions() as db:
            self.assertEqual(db.query(Post).count(), 1)
            self.assertEqual(db.query(Look).count(), 1)
