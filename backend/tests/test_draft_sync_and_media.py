from unittest import TestCase

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from starlette.routing import Match

from app.db import Base
from app.main import app
from app.models import PostDraft, User
from app.routers.post_drafts import create_post_draft, delete_post_draft, update_post_draft
from app.schemas import PostDraftRequest


class DraftSyncTests(TestCase):
    def test_retry_update_and_deletion_share_one_draft(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(nickname="Test", handle="@draft")
            db.add(user)
            db.commit()
            payload = PostDraftRequest(client_key="device-134", title="first")
            first = create_post_draft(payload, user, db)["draft"]
            second = create_post_draft(payload, user, db)
            self.assertFalse(second["created"])
            self.assertEqual(first["id"], second["draft"]["id"])
            update_post_draft(first["id"], PostDraftRequest(title="edited"), user, db)
            self.assertEqual(db.query(PostDraft).one().title, "edited")
            delete_post_draft(first["id"], user, db)
            with self.assertRaises(HTTPException) as error:
                create_post_draft(payload, user, db)
            self.assertEqual(error.exception.status_code, 410)

    def test_public_media_mounts_exclude_private_inputs(self):
        def routed(path):
            scope = {"type": "http", "path": path, "method": "GET", "root_path": ""}
            return any(route.matches(scope)[0] == Match.FULL for route in app.routes)

        self.assertFalse(routed("/media/ai-tryon/42/hand.png"))
        for folder in ("posts", "avatars", "ai-tryon/results"):
            self.assertTrue(routed(f"/media/{folder}/sample.png"))
