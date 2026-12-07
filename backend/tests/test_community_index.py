import json
from unittest import TestCase
from unittest.mock import patch

import httpx
from pydantic import SecretStr

from app import community_index as index
from app.models import Look, Post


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
            self.assertEqual(data["points"][0]["id"], 7)
            self.assertIn("fingerprint", data["points"][0]["payload"])
            return httpx.Response(200)

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            index._upsert(client, [self.row])
        self.assertEqual(self.row[0].embedding_status, "indexed")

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
