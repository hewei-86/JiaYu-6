from datetime import datetime,timedelta
import unittest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models import User
from app.db import Base
from app.salon_models import Consultation, Merchant, SalonReservedTime
from app.routers import salon_business as api


class Lifecycle(unittest.TestCase):
    def setUp(self):
        engine=create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db=db=Session(engine)
        self.addCleanup(db.close)
        self.customer,self.owner,self.other=[User(id=i,nickname=str(i),handle=str(i)) for i in range(1,4)]
        db.add_all([self.customer,self.owner,self.other,Merchant(id=1,owner_id=2,status="approved",name="a",kind="studio",area="a"),
                    Consultation(id=1,customer_id=1,merchant_id=1,request_key="a")])
        db.commit()
        self.start=datetime.now(api.LOCAL_TIME).replace(tzinfo=None,minute=0,second=0,microsecond=0)+timedelta(days=1)
        api.submit_quote(1,api.QuoteInput(price_min=1,price_max=2,start_at=self.start,duration=30),self.owner,db)
        api.confirm_quote(1,api.ConfirmInput(quote_id=1),self.customer,db)

    def act(self, action, who=None, **kw):
        return api.change_booking(1,api.TransitionInput(action=action,quote_id=1,**kw),who or self.owner,self.db)["status"]

    def test_path(self):
        for action in ["finish","start","no_show"]:
            with self.assertRaises(HTTPException): self.act(action)
        with self.assertRaises(HTTPException): self.act("wait",self.customer)
        with self.assertRaises(HTTPException): self.act("cancel",self.other)
        self.assertEqual(self.act("wait"),"waiting")
        with self.assertRaises(HTTPException): self.act("no_show")
        self.assertEqual(self.act("start"),"servicing")
        with self.assertRaises(HTTPException): self.act("cancel")
        self.assertEqual(self.act("finish"),"completed")
        self.assertEqual(self.db.query(SalonReservedTime).count(),0)
        with self.assertRaises(HTTPException): self.act("finish")

    def test_customer_cancel(self):
        self.assertEqual(self.act("cancel",self.customer),"customer_cancelled")
        self.assertEqual(self.db.query(SalonReservedTime).count(),0)

    def test_merchant_cancel(self):
        self.assertEqual(self.act("cancel"),"merchant_cancelled")
        self.assertEqual(self.db.query(SalonReservedTime).count(),0)

    def test_no_show(self):
        from unittest.mock import patch
        self.act("wait")
        with patch("app.services.booking._future",return_value=False):
            self.assertEqual(self.act("no_show"),"no_show")
        self.assertEqual(self.db.query(SalonReservedTime).count(),0)

    def test_reschedule(self):
        conflict=self.start+timedelta(hours=2)
        self.db.add(SalonReservedTime(merchant_id=1,start_at=conflict,consultation_id=2))
        self.db.commit()
        with self.assertRaises(HTTPException): self.act("reschedule",self.customer,start_at=conflict)
        self.assertEqual(self.db.query(SalonReservedTime).filter_by(consultation_id=1).count(),2)
        self.assertEqual(self.act("reschedule",self.customer,start_at=self.start+timedelta(hours=1)),"confirmed")
        with self.assertRaises(HTTPException): self.act("cancel")
        self.assertIsNone(self.db.get(SalonReservedTime,(1,self.start)))
