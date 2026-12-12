from datetime import datetime, timedelta
from unittest import TestCase

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from app import models
from app.db import Base, get_db
from app.security import create_access_token


class SalonBookingTests(TestCase):
    def test_admission_to_confirmation_through_http_with_separate_accounts(self):
        from app.routers import salon_business as salon

        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        sessions = sessionmaker(engine)
        with sessions() as db:
            stylist = models.User(nickname="美甲师", handle="@stylist")
            visitor = models.User(nickname="顾客", handle="@visitor")
            operator = models.AdminUser(username="operator", password_hash="unused")
            db.add_all([stylist, visitor, operator])
            db.commit()

            def bearer(account, kind):
                return {"Authorization": "Bearer " + create_access_token(account.id, kind, auth_method="phone")}

            stylist_auth = bearer(stylist, "user")
            visitor_auth = bearer(visitor, "user")
            admin_auth = bearer(operator, "admin")
            operator_name = operator.display_name
        app = FastAPI()
        app.include_router(salon.router)

        def database():
            with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = database
        client = TestClient(app)
        self.addCleanup(client.close)
        admin_path = f"{salon.router.prefix}/admin/salon-merchants"
        path = f"{salon.router.prefix}/salon-business"
        self.assertEqual(client.get(admin_path, headers=visitor_auth).status_code, 403)
        application = client.put(f"{path}/application", headers=stylist_auth,
                                 json={"name": "试点门店", "kind": "store", "area": "杭州", "poi_id": "test-POI-9"})
        self.assertEqual(application.status_code, 200, application.text)
        merchant_id = application.json()["id"]
        self.assertEqual(client.get(f"{path}/merchants").json(), [])
        queue = client.get(admin_path, headers=admin_auth, params={"status": "pending", "q": "杭州", "limit": 1}).json()
        self.assertEqual(queue["total"], 1)
        self.assertEqual(queue["merchants"][0]["id"], merchant_id)
        self.assertEqual(client.get(admin_path, headers=admin_auth, params={"q": "不存在"}).json()["total"], 0)
        reviewed = client.post(f"{admin_path}/{merchant_id}/review", headers=admin_auth, json={"status": "approved"})
        self.assertEqual(reviewed.status_code, 200, reviewed.text)
        review_detail = client.get(f"{admin_path}/{merchant_id}", headers=admin_auth).json()
        self.assertEqual(review_detail["history"][0]["status"], "approved")
        self.assertEqual(review_detail["history"][0]["admin_name"], operator_name)
        self.assertEqual(client.get(f"{path}/merchants").json()[0]["poi_id"], "test-POI-9")
        created = client.post(f"{path}/consultations", headers=visitor_auth,
                              json={"request_key": "http-flow-2026-01", "merchant_id": merchant_id, "notes": "做贝母短甲"})
        self.assertEqual(created.status_code, 201, created.text)
        detail = f"{path}/consultations/{created.json()['id']}"
        start = (datetime.now(salon.LOCAL_TIME) + timedelta(days=4)).replace(hour=10, minute=0, second=0, microsecond=0)
        quote = {"price_min": 150, "price_max": 180, "start_at": start.isoformat(), "duration": 60}
        self.assertEqual(client.post(f"{detail}/quote", headers=visitor_auth, json=quote).status_code, 404)
        offered = client.post(f"{detail}/quote", headers=stylist_auth, json=quote)
        self.assertEqual(offered.status_code, 200, offered.text)
        offer_id = offered.json()["quote"]["id"]
        confirmed = client.post(f"{detail}/confirm", headers=visitor_auth, json={"quote_id": offer_id})
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        self.assertEqual(confirmed.json()["status"], "confirmed")

    def test_only_current_quote_can_be_confirmed_and_overlaps_are_blocked(self):
        from app.routers import salon_business as salon

        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with Session(engine) as db:
            Base.metadata.create_all(db.bind)
            owner, first, second = [
                models.User(nickname=name, handle=f"@{name}") for name in ("owner", "first", "second")
            ]
            admin = models.AdminUser(username="reviewer", password_hash="unused")
            db.add_all([owner, first, second, admin])
            db.flush()
            profile = salon.MerchantInput(name="Test Nail Studio", kind="independent", area="杭州", specialties="法式")
            merchant = salon.submit_application(profile, owner, db)
            self.assertEqual(salon.list_merchants(db), [])
            salon.review_merchant(
                merchant["id"], salon.ReviewInput(status="approved"), admin, db, Request({"type": "http", "headers": []}),
            )
            self.assertEqual(salon.list_merchants(db)[0]["name"], profile.name)
            self.assertEqual(db.scalar(select(models.AuditLog)).action, "salon_merchant.review")
            start = (datetime.now() + timedelta(days=4)).replace(hour=10, minute=0, second=0, microsecond=0)

            def consult(customer, key, when):
                item = salon.ConsultationInput(request_key=key, merchant_id=merchant["id"], notes="做一套短甲")
                request = salon.create_consultation(item, customer, db)
                self.assertEqual(salon.create_consultation(item, customer, db)["id"], request["id"])
                quote = salon.QuoteInput(price_min=100, price_max=150, start_at=when, duration=60)
                first_quote = salon.submit_quote(request["id"], quote, owner, db)
                latest = salon.submit_quote(request["id"], quote, owner, db)
                return request["id"], first_quote["quote"]["id"], latest["quote"]["id"]

            first_id, old, current = consult(first, "a" * 24, start)
            second_id, _, second_quote = consult(second, "b" * 24, start + timedelta(minutes=30))
            with self.assertRaises(HTTPException) as expired:
                salon.confirm_quote(first_id, salon.ConfirmInput(quote_id=old), first, db)
            self.assertEqual(expired.exception.status_code, 409)
            with self.assertRaises(HTTPException) as hidden:
                salon.consultation_detail(first_id, second, db)
            self.assertEqual(hidden.exception.status_code, 404)
            booked = salon.confirm_quote(first_id, salon.ConfirmInput(quote_id=current), first, db)
            self.assertEqual(booked["status"], "confirmed")
            with self.assertRaises(HTTPException) as overlap:
                salon.confirm_quote(second_id, salon.ConfirmInput(quote_id=second_quote), second, db)
            self.assertEqual(overlap.exception.status_code, 409)

    def test_consultation_photo_is_only_returned_for_currently_public_post(self):
        from app.routers import salon_business as salon
        from app.salon_models import Merchant

        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with Session(engine) as db:
            Base.metadata.create_all(db.bind)
            merchant_user = models.User(nickname="商家", handle="@salon")
            customer = models.User(nickname="顾客", handle="@customer")
            db.add_all([merchant_user, customer])
            db.flush()
            merchant = Merchant(owner_id=merchant_user.id, name="美甲工作室", kind="store", area="杭州", status="approved")
            look = models.Look(user_id=customer.id, name="贝母", shape="almond")
            db.add_all([merchant, look])
            db.flush()
            post = models.Post(user_id=customer.id, look_id=look.id, title="贝母", cover_url="/media/shell.jpg")
            db.add(post)
            db.commit()
            data = {"request_key": "a" * 24, "merchant_id": merchant.id, "post_id": post.id}
            item = salon.create_consultation(salon.ConsultationInput(**data), customer, db)
            self.assertEqual(salon.consultation_detail(item["id"], merchant_user, db)["reference_image"], "/media/shell.jpg")
            post.visibility = "private"
            db.commit()
            self.assertIsNone(salon.consultation_detail(item["id"], merchant_user, db)["reference_image"])
            data["request_key"] = "b" * 24
            with self.assertRaises(HTTPException) as hidden:
                salon.create_consultation(salon.ConsultationInput(**data), customer, db)
            self.assertEqual(hidden.exception.status_code, 404)
