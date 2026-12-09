from unittest import TestCase
from unittest.mock import Mock, patch

from app import assistant_service as advisor
from app.models import AssistantMessage, Look, Post
from app.schemas import AssistantMessageRequest


class AdvisorFollowupTests(TestCase):
    def setUp(self):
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
        for query in ("你好", "谢谢", "猫眼和镜面有什么区别？", "猫眼怎么做？", "推荐一款手机"):
            with self.subTest(query=query):
                db = Mock()
                db.query.return_value.filter.return_value.order_by.return_value.all.return_value = self.history
                thread = Mock(title="已有对话")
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
        db = Mock()
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = self.history
        works = Mock()
        works.filter.return_value.all.return_value = [self.rows[1]]
        with patch.object(advisor, "public_works", return_value=works), patch.object(advisor, "_qwen_reply", return_value="文字解答") as answer, patch.object(advisor, "semantic_ranks") as search:
            reply = advisor.create_reply(db, Mock(title="已有对话"), AssistantMessageRequest(content="第二款是猫眼吗？"))
        self.assertEqual(answer.call_args.args[2][0][0].id, 2)
        self.assertEqual(reply["assistant_message"]["cards"], [])
        search.assert_not_called()

    def test_no_unrelated_cards_when_search_has_no_matches(self):
        with patch.object(advisor, "semantic_ranks", return_value={}):
            self.assertEqual(self.select("找几款橙色碎花美甲"), [])

    def test_selection_returns_only_matching_community_cards(self):
        db = Mock()
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
        works = Mock()
        works.all.return_value = self.rows
        with patch.object(advisor, "public_works", return_value=works), patch.object(advisor, "_qwen_reply", return_value=""), patch.object(advisor, "semantic_ranks", return_value={}):
            result = advisor.create_reply(db, Mock(title="已有对话"), AssistantMessageRequest(content="通勤做什么美甲？"))
        self.assertEqual(set(result["assistant_message"]["sources"]), {2, 5})
