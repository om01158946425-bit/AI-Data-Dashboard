import unittest

from app.core.plans import ALL_THEMES, FREE_THEMES, PLANS, get_plan, public_view


class Plans(unittest.TestCase):
    def test_each_plan_includes_at_least_the_previous_one(self):
        order = ["free", "pro", "business", "enterprise"]
        for lo, hi in zip(order, order[1:]):
            a, b = PLANS[lo], PLANS[hi]
            self.assertTrue(a.features <= b.features)
            self.assertTrue(a.themes <= b.themes)
            self.assertGreaterEqual(b.max_upload_mb, a.max_upload_mb)
            for field in ("max_projects", "max_datasets"):
                self.assertTrue(getattr(b, field) is None or getattr(b, field) >= getattr(a, field))

    def test_free_is_limited_and_unknown_plans_fall_back_to_free(self):
        free = PLANS["free"]
        self.assertEqual(free.features, frozenset())
        self.assertEqual(free.themes, frozenset(FREE_THEMES))
        self.assertLess(len(FREE_THEMES), len(ALL_THEMES))
        self.assertIs(get_plan("nonsense"), free)
        self.assertIs(get_plan(None), free)

    def test_public_view_is_plain_data(self):
        import json
        json.dumps([public_view(p) for p in PLANS.values()])
        self.assertIsNone(public_view(PLANS["enterprise"])["max_projects"])


if __name__ == "__main__":
    unittest.main()
