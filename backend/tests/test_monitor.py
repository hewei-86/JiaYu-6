import json
import logging
import unittest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db import Base
from app import models
from app.observability import RequestTrace, trace_headers, trace, summary
from app.redaction import JsonFormatter, install


class Monitoring(unittest.TestCase):
    def test_trace(self):
        install()
        app = FastAPI()
        app.add_middleware(RequestTrace)

        @app.get("/test")
        def check(request:Request):
            logging.getLogger("app.test").warning("password=fixture")
            return [request.state.request_id, trace_headers()["X-Request-ID"]]

        @app.get("/failure")
        def failure():
            raise ValueError("password=fixture")

        with TestClient(app) as client, self.assertLogs("app", level="INFO") as logs:
            response = client.get("/test?password=fixture")
            rid = response.headers["x-request-id"]
            self.assertEqual(response.json(), [rid,rid])
            failed = client.get("/failure")
            self.assertEqual(failed.status_code,500)
            self.assertNotEqual(failed.headers["x-request-id"],rid)
            self.assertEqual(failed.json()["request_id"],failed.headers["x-request-id"])
        rows = [json.loads(JsonFormatter().format(row)) for row in logs.records]
        self.assertNotIn("fixture",str(rows))
        self.assertGreaterEqual(sum(row["request_id"]==rid for row in rows),2)
        self.assertFalse(trace.get())

    def test_monitor(self):
        engine=create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            data=summary(db)
            self.assertEqual(data["queued"],0)
            self.assertIsNone(data["tryon_success"])
            self.assertGreaterEqual(data["disk_percent"],0)
