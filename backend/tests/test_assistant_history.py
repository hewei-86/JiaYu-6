from unittest import TestCase

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AssistantThread, User
from app.routers import assistant
from app.schemas import AssistantMessageRequest
from app import salon_models  # Registers the models before creating test tables.


class AssistantHistoryTests(TestCase):
    def test_deleted_threads_are_hidden_and_cannot_be_reopened_or_continued(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            owner = User(nickname="Owner", handle="@owner")
            other = User(nickname="Other", handle="@other")
            db.add_all([owner, other])
            db.flush()
            conversation = AssistantThread(user_id=owner.id, title="Conversation")
            db.add(conversation)
            db.commit()
            identifier = conversation.id
            with self.assertRaises(HTTPException) as forbidden:
                assistant.delete_thread(identifier, other, db)
            self.assertEqual(forbidden.exception.status_code, 404)
            assistant.delete_thread(identifier, owner, db)
            assistant.delete_thread(identifier, owner, db)
            self.assertEqual(assistant.list_threads(owner, db), {
                "threads": [], "deleted_thread_ids": [identifier],
            })
            self.assertEqual(assistant.list_threads(other, db)["deleted_thread_ids"], [])
            with self.assertRaises(HTTPException) as inaccessible:
                assistant.get_thread(identifier, owner, db)
            self.assertEqual(inaccessible.exception.status_code, 404)
            with self.assertRaises(HTTPException) as closed:
                assistant.send_message(identifier, AssistantMessageRequest(content="Continue"), owner, db)
            self.assertEqual(closed.exception.status_code, 404)
