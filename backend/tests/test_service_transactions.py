import unittest
from unittest.mock import patch
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.db import Base
from app.models import User, Post, Look, IndexTask
from app.services import publishing
from app.schemas import PostCreateRequest


class PublicationTransaction(unittest.TestCase):
    def test_outbox_failure_rolls_back_publication(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=1, nickname="test", handle="author")
            db.add(user)
            db.commit()
            request = PostCreateRequest(title="example")
            with patch("app.repositories.posts.enqueue", side_effect=RuntimeError("queue")):
                with self.assertRaises(RuntimeError):
                    publishing.publish(db, user, request)
            for model in [Post, Look, IndexTask]:
                self.assertIsNone(db.scalar(select(model)))
            post = publishing.publish(db, user, request)
            self.assertEqual(db.scalar(select(IndexTask.post_id)), post.id)
