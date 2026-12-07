from unittest import TestCase
from unittest.mock import patch

from app import assistant_service as advisor
from app.models import AssistantMessage, Look, Post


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
