from unittest import TestCase

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AssistantMessage, AssistantThread, User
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

    def test_page_cursor_preserves_complete_order_and_excludes_new_messages(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            owner = User(id=1, nickname="Owner", handle="@owner")
            thread = AssistantThread(id=1, user_id=1)
            db.add_all([owner, thread])
            db.add_all(AssistantMessage(thread_id=1, role="user", content=str(i)) for i in range(105))
            db.commit()
            latest = assistant.get_thread(1, owner, db)
            self.assertEqual(len(latest["messages"]), 100)
            db.add(AssistantMessage(thread_id=1, role="user", content="later"))
            db.commit()
            earlier = assistant.get_thread(1, owner, db, before_id=latest["next_before_id"])
            self.assertIsNone(earlier["next_before_id"])
            combined = earlier["messages"] + latest["messages"]
            self.assertEqual([m["content"] for m in combined], [str(i) for i in range(105)])
