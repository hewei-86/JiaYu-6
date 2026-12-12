import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import assistant_service as service
from app.routers import assistant
from app.db import Base, get_db
from app.models import AssistantThread, AssistantMessage, User
from app.deps import get_current_user
from evaluate_retrieval import evaluate
import httpx
import json


class Streams(unittest.TestCase):
    def test_provider(self):
        with patch.object(httpx,"stream") as provider:
            lines=provider.return_value.__enter__.return_value
            parts=[]
            lines.iter_lines.return_value=['data: {"choices":[{"delta":{"content":"你好"}}]}','data: [DONE]']
            self.assertEqual(service._stream_qwen("local",{}, {}, parts.append),"你好")
            self.assertEqual(parts,["你好"])
            lines.iter_lines.return_value=[]
            with self.assertRaises(ValueError):
                service._stream_qwen("local",{}, {},parts.append)

    def test_stream_replay(self):
        engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        sessions=sessionmaker(engine,expire_on_commit=False)
        user=User(id=1,nickname="visitor",handle="visitor")
        with sessions() as db:
            db.add_all([user,AssistantThread(user_id=1,id=1)])
            db.commit()
        app=FastAPI()
        app.include_router(assistant.router)
        def local_db():
            with sessions() as db:
                yield db
        app.dependency_overrides[get_db]=local_db
        app.dependency_overrides[get_current_user]=lambda:user
        def generate(*args):
            service.stream_output.get()("你好")
            return "你好"
        url=assistant.router.prefix+"/assistant/threads/1/messages"
        body={"content":"你好","client_msg_id":"replay"}
        with TestClient(app) as client, patch("app.db.SessionLocal",sessions), patch.object(service,"_qwen_reply",side_effect=generate) as model:
            events=[json.loads(line) for line in client.post(url+"/stream",json=body).text.splitlines()]
            self.assertEqual(events[0],{"delta":"你好"})
            self.assertEqual(events[-1]["result"],client.post(url,json=body).json())
            model.assert_called_once()
        with sessions() as db:
            self.assertEqual(db.query(AssistantMessage).count(),2)

    def test_dataset(self):
        result=evaluate()
        self.assertEqual(result["intent_accuracy"],1)
        self.assertEqual(result["hit_at_3"],1)
