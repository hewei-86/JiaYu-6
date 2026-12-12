from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Comment, Favorite, Like, Look, Post, User
from app.routers import user


class PostReactionsTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.engine = create_engine(f"sqlite:///{Path(directory.name) / 'test.db'}")
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            db.add_all(User(id=i, nickname=str(i), handle=f"@{i}") for i in range(1, 7))
            db.add(Look(id=1, user_id=1, name="Design"))
            db.flush()
            db.add_all(Post(id=i, user_id=1, look_id=1, title=str(i), like_count=10,
                            favorite_count=10, visibility="private" if i == 2 else "public")
                       for i in range(1, 6))
            db.commit()

    def test_concurrent_set_and_retry_preserve_counts_and_legacy_toggle(self):
        for route, model, count in [(user.toggle_like, Like, "like_count"),
                                    (user.toggle_favorite, Favorite, "favorite_count")]:
            barrier = Barrier(6)

            def react(i):
                with Session(self.engine) as db:
                    viewer = db.get(User, i)
                    barrier.wait(timeout=10)
                    route(1, viewer, db, active=True)
                    route(1, viewer, db, active=True)

            with ThreadPoolExecutor(6) as workers:
                list(workers.map(react, [1, 1, 2, 3, 4, 5]))
            with Session(self.engine) as db:
                self.assertEqual(db.query(model).count(), 5)
                self.assertEqual(getattr(db.get(Post, 1), count), 15)
                self.assertEqual(route(1, db.get(User, 1), db)[count], 14)
                self.assertEqual(route(1, db.get(User, 1), db, active=False)[count], 14)

    def test_favorites_cursor_is_account_scoped_and_skips_hidden_posts(self):
        with Session(self.engine) as db:
            db.add_all(Favorite(user_id=1, post_id=i) for i in range(1, 5))
            db.add(Favorite(user_id=2, post_id=5))
            db.commit()
            account = db.get(User, 1)
            statements = []
            def record_sql(_conn, _cursor, statement, *_args):
                statements.append(statement)
            event.listen(self.engine, "before_cursor_execute", record_sql)
            self.addCleanup(event.remove, self.engine, "before_cursor_execute", record_sql)
            first = user.list_favorites(current=account, db=db, limit=2, before=None)
            self.assertEqual(len(statements), 1)
            self.assertEqual([p["id"] for p in first["posts"]], [4, 3])
            second = user.list_favorites(current=account, db=db, limit=2, before=first["next_cursor"])
            self.assertEqual([p["id"] for p in second["posts"]], [1])
            self.assertIsNone(second["next_cursor"])

    def test_feed_page_includes_viewer_flags_and_published_comment_counts(self):
        with Session(self.engine) as db:
            db.add_all([Like(user_id=1, post_id=1), Favorite(user_id=1, post_id=1),
                        Comment(user_id=2, post_id=1, content="visible"),
                        Comment(user_id=2, post_id=1, content="hidden", status="hidden")])
            db.commit()
            for viewer in [db.get(User, 1), None]:
                page = user.list_posts(limit=5, viewer=viewer, db=db)["posts"]
                post = next(row for row in page if row["id"] == 1)
                self.assertEqual(post["liked"], viewer is not None)
                self.assertEqual(post["favorited"], viewer is not None)
                self.assertEqual(post["comment_count"], 1)
                self.assertEqual(post["author"]["id"], 1)
                self.assertEqual(post["look"]["id"], 1)
