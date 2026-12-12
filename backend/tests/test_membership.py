import base64
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit

import httpx
from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, get_db
from app.models import TryonJob, User
from app.schemas import AiTryonCreateRequest


class MembershipTests(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.engine = create_engine(f"sqlite:///{Path(scratch.name) / 'membership.db'}")
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine, expire_on_commit=False)
        self.addCleanup(self.db.close)
        self.user = User(nickname="Tester", handle="@test")
        self.other = User(nickname="Other", handle="@other")
        self.db.add_all([self.user, self.other])
        self.db.commit()

    def modules(self):
        from app import membership_service as service
        from app.routers import membership as router

        return service, router

    def enable_simulation(self):
        return patch.dict(vars(settings), {
            "environment": "development",
            "allow_simulated_membership_payment": True,
            "alipay_sandbox_enabled": False,
        })

    def test_payment_is_account_scoped_idempotent_and_grants_30_days(self):
        service, router = self.modules()
        now = datetime(2026, 12, 1, 12)
        with self.enable_simulation(), patch.object(service, "utcnow", return_value=now), patch.object(router, "utcnow", return_value=now):
            order = router.create_order(self.user, self.db)
            self.assertEqual(router.create_order(self.user, self.db)["id"], order["id"])
            with self.assertRaises(HTTPException) as foreign:
                router.simulate_payment(order["id"], self.other, self.db)
            self.assertEqual(foreign.exception.status_code, 404)
            self.db.rollback()
            paid = router.simulate_payment(order["id"], self.user, self.db)
            self.assertEqual(router.simulate_payment(order["id"], self.user, self.db), paid)
            self.assertEqual(paid["price_cents"], 1290)
            self.assertEqual(paid["expires_at"], "2026-12-31T12:00:00Z")
            self.assertEqual(router.get_membership(self.user, self.db)["remaining_quota"], 23)
            with self.assertRaises(HTTPException) as active:
                router.create_order(self.user, self.db)
            self.assertEqual(active.exception.status_code, 409)

    def test_simulation_is_disabled_in_production_even_with_flag(self):
        service, router = self.modules()
        with self.enable_simulation():
            order = router.create_order(self.user, self.db)
            router.simulate_payment(order["id"], self.user, self.db)
        with patch.dict(vars(settings), {"environment": "production", "allow_simulated_membership_payment": True}):
            membership = router.get_membership(self.user, self.db)
            self.assertFalse(membership["simulation_enabled"])
            self.assertFalse(membership["active"])
            self.assertEqual(membership["orders"], [])
            self.assertEqual(service.remaining_tryons(self.db, self.user), 3)
            with self.assertRaises(HTTPException) as blocked:
                router.create_order(self.user, self.db)
            self.assertEqual(blocked.exception.status_code, 404)

    def test_reconcile_and_replay(self):
        from app.routers.admin import reconcile_membership
        from app.models import AdminUser, AuditLog
        from fastapi import Request
        _, router = self.modules()
        with patch.dict(vars(settings), dict(environment="development",alipay_sandbox_enabled=True,
                alipay_app_id="test", alipay_seller_id="test",alipay_private_key_file="test",alipay_public_key_file="test")):
            order=router.create_order(self.user,self.db)
            admin=AdminUser(username="staff",password_hash="unused")
            self.db.add(admin)
            self.db.commit()
            request=Request({"type":"http","headers":[]})
            payload=dict(out_trade_no=order["id"],total_amount="12.90",trade_status="TRADE_SUCCESS",trade_no="example")
            with patch.object(router.alipay_sandbox,"query_trade",return_value=payload) as provider:
                first=reconcile_membership(order["id"],request,admin,self.db)
                again=reconcile_membership(order["id"],request,admin,self.db)
                self.assertEqual(first,again)
                self.assertEqual(first["lifecycle"],"active")
                provider.assert_called_once()
                self.assertEqual(self.db.query(AuditLog).count(),1)
                self.assertEqual(router.get_membership(self.user,self.db)["member_remaining"],20)

    def test_simulated_order_expiry(self):
        _, router = self.modules()
        with self.enable_simulation():
            old=router.create_order(self.user,self.db)
            with patch.object(router,"utcnow",return_value=router.utcnow()+timedelta(minutes=31)):
                with self.assertRaises(HTTPException): router.simulate_payment(old["id"],self.user,self.db)
                self.db.rollback()
                self.assertNotEqual(old["id"],router.create_order(self.user,self.db)["id"])

    def test_sandbox_payment_validates_amount_and_is_idempotent(self):
        service, router = self.modules()
        configured = {
            "environment": "development", "allow_simulated_membership_payment": True,
            "alipay_sandbox_enabled": True, "alipay_app_id": "test-app", "alipay_seller_id": "test-seller",
            "alipay_private_key_file": "app.txt", "alipay_public_key_file": "alipay.txt",
        }
        with patch.dict(vars(settings), configured):
            order = router.create_order(self.user, self.db)
            self.assertEqual(order["payment_method"], "alipay_sandbox")
            self.assertFalse(router.get_membership(self.user, self.db)["simulation_enabled"])
            payload = {"out_trade_no": order["id"], "trade_no": "transaction-1", "total_amount": "0.01",
                       "trade_status": "TRADE_SUCCESS", "app_id": "test-app", "seller_id": "test-seller"}
            with self.assertRaises(HTTPException):
                router.apply_sandbox_payment(self.db, payload, notification=True)
            self.db.rollback()
            self.assertFalse(router.get_membership(self.user, self.db)["active"])
            payload["total_amount"] = "12.90"
            first = router.apply_sandbox_payment(self.db, payload, notification=True)
            second = router.apply_sandbox_payment(self.db, payload, notification=True)
            self.assertEqual(first.paid_at, second.paid_at)
            self.assertEqual(service.remaining_tryons(self.db, self.user), 23)

    def test_sandbox_checkout_and_query_verify_rsa2(self):
        from app import alipay_sandbox

        key = RSA.generate(2048)
        with TemporaryDirectory() as folder:
            private_file = Path(folder) / "app.txt"
            public_file = Path(folder) / "alipay.txt"
            private_file.write_bytes(key.export_key())
            public_file.write_bytes(key.public_key().export_key())
            with patch.dict(vars(settings), {"alipay_private_key_file": str(private_file), "alipay_public_key_file": str(public_file)}):
                url = alipay_sandbox.checkout_url("a" * 32, 1290)
                fields = dict(parse_qsl(urlsplit(url).query))
                sign = fields.pop("sign")
                plain = "&".join(f"{name}={value}" for name, value in sorted(fields.items()))
                pkcs1_15.new(key.public_key()).verify(SHA256.new(plain.encode()), base64.b64decode(sign))
                self.assertEqual(json.loads(fields["biz_content"])["total_amount"], "12.90")
                self.assertEqual(fields["method"], "alipay.trade.page.pay")
                self.assertEqual(urlsplit(url).hostname, "openapi-sandbox.dl.alipaydev.com")
                body = '{"code":"10000","trade_status":"TRADE_SUCCESS","total_amount":12.90}'
                signature = base64.b64encode(pkcs1_15.new(key).sign(SHA256.new(body.encode()))).decode()

                def response(content):
                    raw = '{"alipay_trade_query_response":' + content + ',"sign":"' + signature + '"}'
                    return httpx.Response(200, content=raw, request=httpx.Request("GET", alipay_sandbox.GATEWAY))

                with patch.object(alipay_sandbox.httpx, "get", return_value=response(body)):
                    self.assertEqual(alipay_sandbox.query_trade("a" * 32)["trade_status"], "TRADE_SUCCESS")
                with patch.object(alipay_sandbox.httpx, "get", return_value=response(body.replace("12.90", "0.01"))):
                    with self.assertRaises(alipay_sandbox.SandboxError):
                        alipay_sandbox.query_trade("a" * 32)

    def test_sandbox_notification_rejects_forgery_before_activating_membership(self):
        _, router = self.modules()
        provider = RSA.generate(2048)
        with TemporaryDirectory() as folder:
            public_file = Path(folder) / "alipay.txt"
            public_file.write_bytes(provider.public_key().export_key())
            with patch.dict(vars(settings), {
                "environment": "development", "alipay_sandbox_enabled": True,
                "alipay_app_id": "test-app", "alipay_seller_id": "test-seller",
                "alipay_public_key_file": str(public_file), "alipay_private_key_file": "unused",
            }):
                order = router.create_order(self.user, self.db)
                web = FastAPI()
                web.include_router(router.router)

                def test_db():
                    with Session(self.engine) as db:
                        yield db

                web.dependency_overrides[get_db] = test_db
                notify = f"{settings.api_prefix}/membership/alipay/notify"
                form = {"app_id": "test-app", "seller_id": "test-seller", "out_trade_no": order["id"],
                        "trade_no": "sandbox-trade", "total_amount": "12.90", "trade_status": "TRADE_SUCCESS"}
                plain = "&".join(f"{key}={value}" for key, value in sorted(form.items()))
                valid_sign = base64.b64encode(pkcs1_15.new(provider).sign(SHA256.new(plain.encode()))).decode()
                with TestClient(web) as client:
                    self.assertEqual(client.post(notify, data={**form, "sign": "AAAA", "sign_type": "RSA2"}).text, "failure")
                    self.assertFalse(router.get_membership(self.user, self.db)["active"])
                    signed = {**form, "sign": valid_sign, "sign_type": "RSA2"}
                    self.assertEqual(client.post(notify, data=signed).text, "success")
                    self.assertEqual(client.post(notify, data=signed).text, "success")
                    self.db.expire_all()
                    self.assertTrue(router.get_membership(self.user, self.db)["active"])

    def test_tryon_uses_member_balance_and_refund_does_not_credit_a_renewal(self):
        service, router = self.modules()
        from app.routers.ai_tryon import create_ai_tryon_job

        now = datetime(2026, 12, 1, 12)
        payload = AiTryonCreateRequest(hand_image="x" * 100, reference_image="x" * 100, shape="almond")
        with self.enable_simulation(), patch.object(service, "utcnow", return_value=now), patch.object(router, "utcnow", return_value=now):
            order = router.create_order(self.user, self.db)
            router.simulate_payment(order["id"], self.user, self.db)
            with patch.object(settings, "jimeng_api_key", "test"), patch(
                "app.routers.ai_tryon.save_input_image", return_value=("/media/test.png", b"test", "image/png"),
            ):
                first = create_ai_tryon_job(payload, BackgroundTasks(), self.user, self.db)
                second = create_ai_tryon_job(payload, BackgroundTasks(), self.user, self.db)
            self.assertEqual(second["remaining_quota"], 21)
            self.assertEqual(router.get_membership(self.user, self.db)["free_remaining"], 3)
            service.refund_tryon_quota(self.db, self.db.get(TryonJob, first["id"]))
            service.refund_tryon_quota(self.db, self.db.get(TryonJob, first["id"]))
            self.db.commit()
            self.assertEqual(router.get_membership(self.user, self.db)["member_remaining"], 19)
        later = now + timedelta(days=30)
        with self.enable_simulation(), patch.object(service, "utcnow", return_value=later), patch.object(router, "utcnow", return_value=later):
            self.assertEqual(router.get_membership(self.user, self.db)["remaining_quota"], 3)
            new_order = router.create_order(self.user, self.db)
            router.simulate_payment(new_order["id"], self.user, self.db)
            service.refund_tryon_quota(self.db, self.db.get(TryonJob, second["id"]))
            self.db.commit()
            self.assertEqual(router.get_membership(self.user, self.db)["member_remaining"], 20)
            self.assertEqual(router.get_membership(self.user, self.db)["free_remaining"], 3)

    def test_existing_free_quota_and_concurrent_last_try(self):
        service, _ = self.modules()
        self.user.generation_quota = 1
        user_id = self.user.id
        self.db.commit()
        rendezvous = Barrier(2)

        def consume():
            with Session(self.engine) as db:
                user = db.get(User, user_id)
                rendezvous.wait(timeout=4)
                try:
                    job = TryonJob(user_id=user_id)
                    service.charge_tryon_quota(db, user, job)
                    db.commit()
                    return job.id
                except HTTPException as exc:
                    self.assertEqual(exc.status_code, 429)
                    return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(consume) for _ in range(2)]
            charged = [job.result() for job in jobs]
        self.assertEqual(sum(job is not None for job in charged), 1)
        self.db.expire_all()
        self.assertEqual(self.user.generation_quota, 0)
        job = self.db.get(TryonJob, next(job for job in charged if job is not None))
        service.refund_tryon_quota(self.db, job)
        service.refund_tryon_quota(self.db, job)
        self.db.commit()
        self.assertEqual(self.user.generation_quota, 1)
