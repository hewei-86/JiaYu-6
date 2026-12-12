import json
from unittest import TestCase
from unittest.mock import patch

import httpx
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base

from app import community_index as index
from app.models import CommunityIndexPoint, Look, Post, User


class CommunityIndexTests(TestCase):
    def setUp(self):
        config = patch.multiple(index.settings, community_vector_enabled=True,
                                qdrant_url="http://qdrant.test", qwen_api_key=SecretStr("test-token"),
                                community_embedding_dimensions=2)
        config.start()
        self.addCleanup(config.stop)
        self.row = (Post(id=7, title="冰雾", tags=["冷调"]), Look(name="微蓝", shape="almond", nails={}))

    def test_posts_are_embedded_and_written_with_a_revision(self):
        def respond(request):
            data = json.loads(request.content)
            if request.url.path.endswith("/embeddings"):
                self.assertIn("冰雾", data["input"][0])
                self.assertIn("杏仁形", data["input"][0])
                return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.25, 0.75]}]})
            self.assertEqual(request.method, "PUT")
            self.assertEqual(request.url.params["wait"], "true")
            self.assertEqual(data["points"][0]["id"], "new-point")
            self.assertEqual(data["points"][0]["payload"]["post_id"], 7)
            self.assertIn("fingerprint", data["points"][0]["payload"])
            return httpx.Response(200)

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            index._upsert(client, {7: index.document(*self.row)}, {7: "new-point"})

    def test_query_drops_unpublished_candidates_and_stale_revisions(self):
        valid = index._fingerprint(index.document(*self.row))

        def respond(request):
            if request.method == "GET":
                return httpx.Response(200)
            if request.url.path.endswith("/embeddings"):
                return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.25, 0.75]}]})
            return httpx.Response(200, json={"result": {"points": [
                {"id": 88, "payload": {"fingerprint": valid}},
                {"id": 7, "payload": {"fingerprint": "outdated"}},
                {"id": 7, "payload": {"fingerprint": valid}},
            ]}})

        client = httpx.Client(transport=httpx.MockTransport(respond))
        with patch.object(index.httpx, "Client", return_value=client):
            self.assertEqual(index.semantic_ranks("像清晨的雾", [self.row]), {7: 1})

    def test_connection_failure_falls_back_to_no_semantic_ranks(self):
        def unavailable(request):
            raise httpx.ConnectError("offline", request=request)

        client = httpx.Client(transport=httpx.MockTransport(unavailable))
        with patch.object(index.httpx, "Client", return_value=client):
            self.assertEqual(index.semantic_ranks("通勤", [self.row]), {})

    def test_rebuild_activates_only_current_revision_and_cleans_obsolete_ids(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        post, look = self.row
        post.user_id, post.look_id, look.user_id, look.id = 1, 1, 1, 1
        with Session(engine) as db:
            db.add_all([User(id=1, nickname="test", handle="test"), post, look])
            db.commit()
            operations = []

            def respond(request):
                self.assertFalse(db.in_transaction())
                if request.method == "GET":
                    return httpx.Response(200)
                if request.url.path.endswith("/embeddings"):
                    return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0, 1]}]})
                data = json.loads(request.content)
                if request.url.path.endswith("/delete"):
                    operations.append(("delete", data["points"]))
                else:
                    point = data["points"][0]
                    operations.append(("write", point["id"]))
                    if len(operations) == 1:
                        with Session(engine) as editor:
                            editor.get(Post, 7).title = "new revision"
                            editor.commit()
                return httpx.Response(200)

            client = httpx.Client(transport=httpx.MockTransport(respond))
            with patch.object(index.httpx, "Client", return_value=client):
                self.assertEqual(index.rebuild_public_index(db), (1, 0))
            live_post, live_look = index.public_works(db).one()
            self.assertEqual(live_post.embedding_status, "indexed")
            pointer = db.query(CommunityIndexPoint).one()
            self.assertEqual([kind for kind, _ in operations], ["write", "delete", "write", "delete"])
            self.assertEqual(operations[1][1], [operations[0][1]])
            self.assertEqual(pointer.point_id, operations[2][1])
            self.assertNotEqual(pointer.point_id, operations[0][1])
            self.assertEqual(operations[3][1], [7])
            old = (7, operations[0][1], "same content orphan")
            current = (7, pointer.point_id, index._fingerprint(index.document(live_post, live_look)))
            self.assertEqual(index.current_points(db, [old, (7, 7, "legacy"), current]), [current])

    def test_legacy_nail_shapes_skip_invalid_entries(self):
        post, look = self.row
        for value in (None, [], {"left": 3}, {"right": [None, 42, {"finish": {}}]}):
            look.nails = value
            self.assertIsInstance(index.document(post, look), str)
        look.nails = {"left": [None, {"finish": "matte"}]}
        self.assertIn("哑光", index.document(post, look))

    def test_late_hide_cleanup_cannot_delete_republished_point(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        post, look = self.row
        post.user_id, post.look_id, look.user_id, look.id = 1, 1, 1, 1
        deleted = []
        with Session(engine) as db:
            post.status = "hidden"
            db.add_all([User(id=1, nickname="test", handle="test"), post, look,
                        CommunityIndexPoint(post_id=7, collection=index._collection_name(), point_id="old-point")])
            db.commit()

            def respond(request):
                self.assertFalse(db.in_transaction())
                if request.url.path.endswith("/delete"):
                    deleted.extend(json.loads(request.content)["points"])
                    if "old-point" in json.loads(request.content)["points"]:
                        with Session(engine) as editor:
                            editor.get(Post, 7).status = "published"
                            editor.commit()
                            index._sync_batch(editor, client, [7], collection_ready=True)
                    return httpx.Response(200)
                if request.url.path.endswith("/embeddings"):
                    return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0, 1]}]})
                return httpx.Response(200)

            with httpx.Client(transport=httpx.MockTransport(respond)) as client:
                index._sync_batch(db, client, [7])
            self.assertEqual(db.get(Post, 7).embedding_status, "indexed")
            self.assertNotIn(db.query(CommunityIndexPoint).one().point_id, deleted)

    def test_duplicate_orphan_hits_do_not_hide_other_works(self):
        searches = []

        def respond(request):
            if request.method == "GET":
                return httpx.Response(200)
            if request.url.path.endswith("/embeddings"):
                return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0, 1]}]})
            searches.append(json.loads(request.content))
            if len(searches) == 1:
                points = [{"id": f"old-{i}", "payload": {"post_id": 7, "fingerprint": "old"}}
                          for i in range(searches[0]["limit"])]
            else:
                self.assertIn({"has_id": [7]}, searches[1]["filter"]["must_not"])
                points = [{"id": 8, "payload": {"fingerprint": "legacy"}}]
            return httpx.Response(200, json={"result": {"points": points}})

        client = httpx.Client(transport=httpx.MockTransport(respond))
        with patch.object(index.httpx, "Client", return_value=client):
            self.assertIn((8, 8, "legacy"), index.semantic_points("query"))
        self.assertEqual(len(searches), 2)

    def test_crash_after_upload_leaves_previous_point_authoritative(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        post, look = self.row
        post.user_id, post.look_id, look.user_id, look.id = 1, 1, 1, 1
        with Session(engine) as db:
            db.add_all([User(id=1, nickname="test", handle="test"), post, look,
                        CommunityIndexPoint(post_id=7, collection=index._collection_name(), point_id="canonical")])
            db.commit()
            uploaded = []

            def put(_client, _documents, point_ids):
                self.assertFalse(db.in_transaction())
                uploaded.append(point_ids[7])
                raise RuntimeError("simulated worker exit")

            with patch.object(index, "_upsert", side_effect=put), self.assertRaises(RuntimeError):
                index._sync_batch(db, None, [7], collection_ready=True)
            fingerprint = index._fingerprint(index.document(*index.public_works(db).one()))
            live = (7, "canonical", fingerprint)
            self.assertEqual(index.current_points(db, [(7, uploaded[0], fingerprint), live]), [live])

    def test_failed_background_attempt_preserves_concurrent_success(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        post, look = self.row
        post.user_id, post.look_id, look.user_id, look.id = 1, 1, 1, 1
        with Session(engine) as db:
            db.add_all([User(id=1, nickname="test", handle="test"), post, look])
            db.commit()

            def fail_after_other_write(_client, _documents, _point_ids):
                with Session(engine) as other:
                    other.get(Post, 7).embedding_status = "indexed"
                    other.add(CommunityIndexPoint(post_id=7, collection=index._collection_name(), point_id="winner"))
                    other.commit()
                raise ValueError("provider failed")

            with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200))) as client:
                with patch.object(index, "_upsert", side_effect=fail_after_other_write):
                    self.assertEqual(index._sync_batch(db, client, [7], collection_ready=True), (0, 1))
            self.assertEqual(db.get(Post, 7).embedding_status, "indexed")
            self.assertEqual(db.query(CommunityIndexPoint).one().point_id, "winner")
