from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base

from app import assistant_service as advisor
from app.models import AssistantMessage, AssistantThread, Look, Post, User
from app.schemas import AssistantMessageRequest, LookCreateRequest, PostCreateRequest, TryonJobRequest


class AdvisorFollowupTests(TestCase):
    def setUp(self):
        config = patch.object(advisor.settings, "community_vector_enabled", False)
        config.start()
        self.addCleanup(config.stop)
        self.rows = [
            (Post(id=i, title=name, tags=tags), Look(name=name, shape="almond", nails={}))
            for i, name, tags in [
                (1, "深红", []), (2, "奶茶", ["通勤"]), (3, "金色", []),
                (4, "派对", []), (5, "浅裸粉", ["通勤"]),
            ]
        ]
        self.history = [
            AssistantMessage(role="user", content="我想找通勤款"),
            AssistantMessage(role="assistant", cards=[{"post_id": i} for i in (1, 2, 3)]),
        ]

    def database(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = Session(engine, expire_on_commit=False)
        self.addCleanup(db.close)
        owner = User(id=42, nickname="Owner", handle="@owner")
        thread = AssistantThread(id=1, user_id=42, title="Conversation")
        db.add_all([owner, thread])
        for post, look in self.rows:
            look.id, look.user_id = post.id, owner.id
            post.user_id, post.look_id = owner.id, look.id
            db.add_all([look, post])
        for message in self.history:
            message.thread_id = thread.id
            message.content = message.content or ""
            db.add(message)
        db.commit()
        return db, thread

    def select(self, query, rows=None):
        return [post.id for post, _, _ in advisor.choose_works(
            self.rows if rows is None else rows, self.history, query
        )]

    def test_ordinal_resolves_last_card_order(self):
        self.assertEqual(self.select("第二款适合我吗"), [2])

    def test_lighter_alternative_retains_preferences(self):
        self.assertEqual(self.select("第二款挺好，有没有更淡一点的")[0], 5)

    def test_withdrawn_reference_is_not_replaced_by_unrelated_card(self):
        self.assertEqual(self.select("试戴第二款", self.rows[2:]), [])

    def test_semantic_match_can_rank_first_without_a_keyword(self):
        with patch.object(advisor, "semantic_ranks", return_value={5: 1, 99: 2}):
            ids = self.select("像清晨的雾一样柔和")
        self.assertEqual(ids[0], 5)
        self.assertNotIn(99, ids)

    def test_card_lookup_does_not_call_vector_provider(self):
        with patch.object(advisor, "semantic_ranks") as search:
            self.assertEqual(self.select("第二款适合我吗"), [2])
        search.assert_not_called()

    def test_explicit_glitter_exclusion_overrides_semantic_match(self):
        self.rows[-1][1].nails = {"left": [{"finish": "glitter"}]}
        with patch.object(advisor, "semantic_ranks", return_value={5: 1}):
            self.assertNotIn(5, self.select("我想要通勤款，不要亮片"))

    def test_plain_conversations_skip_community_search(self):
        db, thread = self.database()
        for query in ("你好", "谢谢", "猫眼和镜面有什么区别？", "猫眼怎么做？", "推荐一款手机"):
            with self.subTest(query=query):
                with patch.object(advisor, "public_works") as works, patch.object(advisor, "_qwen_reply", return_value="文字解答"):
                    reply = advisor.create_reply(db, thread, AssistantMessageRequest(content=query))
                works.assert_not_called()
                self.assertEqual(reply["assistant_message"]["cards"], [])
                self.assertEqual(reply["assistant_message"]["sources"], [])

    def test_selection_and_reference_intents(self):
        for query in ("黄皮适合什么颜色？", "短甲做什么显手长？", "婚礼做什么款好？",
                      "猫眼和镜面哪个更适合我通勤？", "帮我找几款美甲", "我想要一套草莓美甲", "婚礼美甲，温柔一点"):
            self.assertEqual(advisor.recommendation_intent(query, False), "recommend", query)
        self.assertEqual(advisor.recommendation_intent("浅一点，别带亮片", True), "recommend")
        self.assertEqual(advisor.recommendation_intent("想更显白", True), "recommend")
        self.assertEqual(advisor.recommendation_intent("换一批", False), "text")
        self.assertEqual(advisor.recommendation_intent("第二款是猫眼吗？", True), "reference")
        self.assertEqual(advisor.recommendation_intent("只给建议，不要卡片，黄皮适合什么颜色", True), "text")

    def test_reference_answers_with_context_without_returning_cards(self):
        db, thread = self.database()
        with patch.object(advisor, "_qwen_reply", return_value="文字解答") as answer, patch.object(advisor, "semantic_points") as search:
            reply = advisor.create_reply(db, thread, AssistantMessageRequest(content="第二款是猫眼吗？"))
        self.assertEqual(answer.call_args.args[2][0][0].id, 2)
        self.assertEqual(reply["assistant_message"]["cards"], [])
        search.assert_not_called()

    def test_no_unrelated_cards_when_search_has_no_matches(self):
        with patch.object(advisor, "semantic_ranks", return_value={}):
            self.assertEqual(self.select("找几款橙色碎花美甲"), [])

    def test_selection_returns_only_matching_community_cards(self):
        db, thread = self.database()
        with patch.object(advisor, "_qwen_reply", return_value=""), patch.object(advisor, "semantic_points", return_value={}):
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="通勤做什么美甲？"))
        self.assertEqual(set(result["assistant_message"]["sources"]), {2, 5})

    def test_vector_timeout_keeps_keyword_cards(self):
        import httpx
        from app import community_index
        db, thread = self.database()
        with patch.object(advisor, "_qwen_reply", return_value=""), \
                patch.object(community_index, "enabled", return_value=True), \
                patch.object(httpx.Client, "get", side_effect=httpx.ReadTimeout("timeout")) as request:
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="通勤做什么美甲？"))
        request.assert_called_once()
        self.assertEqual(set(result["assistant_message"]["sources"]), {2, 5})

    def test_exact_title_lookup_does_not_lose_to_similarity(self):
        self.rows[0][0].title = "酒红爆闪猫眼"
        self.rows[-1][0].title = "酒红爆闪猫眼 · 12.09"
        with patch.object(advisor, "semantic_ranks") as search:
            self.assertEqual(self.select("帮我找《酒红爆闪猫眼 · 12.09》"), [5])
            self.assertEqual(self.select("酒红爆闪猫眼"), [1])
            self.assertEqual(self.select("帮我找《不存在的标题》"), [])
        search.assert_not_called()

    def test_my_published_posts_filters_to_the_current_user(self):
        self.rows[0][0].title = self.rows[1][0].title = "我的样片"
        db, thread = self.database()
        db.add(User(id=43, nickname="Other", handle="@other"))
        self.rows[1][0].user_id = 43
        db.commit()
        with patch.object(advisor, "_qwen_reply", return_value=""):
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="帮我找我发布的《我的样片》"))
        self.assertEqual(result["assistant_message"]["sources"], [1])

    def test_recent_context_is_bounded_and_provider_calls_hold_no_transaction(self):
        db, thread = self.database()
        db.add_all(AssistantMessage(thread_id=1, role="user", content=str(i)) for i in range(45))
        db.commit()

        def points(_query):
            self.assertFalse(db.in_transaction())
            return {}

        def reply(_query, history, chosen):
            self.assertFalse(db.in_transaction())
            self.assertEqual(len(history), advisor.HISTORY_LIMIT)
            self.assertEqual(history[-1].content, "44")
            self.assertTrue(chosen)
            return "ok"

        with patch.object(advisor, "semantic_points", side_effect=points), patch.object(advisor, "_qwen_reply", side_effect=reply):
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="推荐通勤美甲"))
        self.assertEqual(result["assistant_message"]["content"], "ok")

    def test_thread_deleted_during_generation_does_not_receive_messages(self):
        db, thread = self.database()

        def delete(*_):
            with Session(db.get_bind()) as other:
                other.get(AssistantThread, 1).status = "deleted"
                other.commit()
            return "late answer"

        with patch.object(advisor, "_qwen_reply", side_effect=delete), self.assertRaises(HTTPException):
            advisor.create_reply(db, thread, AssistantMessageRequest(content="你好"))
        self.assertEqual(db.query(AssistantMessage).count(), 2)

    def test_hidden_card_during_generation_is_removed_from_reply(self):
        db, thread = self.database()

        def hide(*_):
            with Session(db.get_bind()) as other:
                other.get(Post, 2).status = "hidden"
                other.commit()
            return "stale answer"

        with patch.object(advisor, "_qwen_reply", side_effect=hide):
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="帮我找《奶茶》"))
        self.assertEqual(result["assistant_message"]["sources"], [])
        self.assertNotIn("stale", result["assistant_message"]["content"])

    def test_malformed_nails_rejected_on_write_and_tolerated_during_ranking(self):
        invalid = {"left": [None, {"finish": []}], "right": "invalid"}
        for model, kwargs in [(LookCreateRequest, {"name": "sample", "nails": invalid}),
                              (PostCreateRequest, {"title": "sample", "nails": invalid}),
                              (TryonJobRequest, {"look_snapshot": {"nails": invalid}})]:
            with self.assertRaises(ValidationError):
                model(**kwargs)
        self.rows[0][1].nails = {"left": [None, {"finish": []}, {"finish": "cat"}], "right": 3}
        self.assertIn(1, self.select("找猫眼美甲"))

    def test_older_matching_work_is_found_outside_recent_and_popular_windows(self):
        db, thread = self.database()
        db.add_all(Post(user_id=42, look_id=1, title=f"filler {i}", tags=[], like_count=50)
                   for i in range(advisor.CATALOG_LIMIT + 5))
        db.commit()
        with patch.object(advisor, "_qwen_reply", return_value="ok"):
            result = advisor.create_reply(db, thread, AssistantMessageRequest(content="推荐通勤美甲"))
        self.assertEqual(set(result["assistant_message"]["sources"]), {2, 5})
