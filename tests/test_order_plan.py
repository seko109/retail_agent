import unittest
from unittest.mock import Mock

from app.services.plan import submit_plan


class OrderPlanTests(unittest.TestCase):
    def setUp(self):
        self.requested = ["headphones", "keyboard"]
        self.candidates = {"keyboard": ("silent", 5000), "headphones": ("black", 3000)}
        self.modify = Mock()

    def submit(self, budget=8000, confirmed=True):
        return submit_plan(self.requested, self.candidates, budget, confirmed, self.modify)

    def test_incomplete_lookup(self):
        del self.candidates["keyboard"]
        self.assertEqual(self.submit(), "incomplete")
        self.modify.assert_not_called()

    def test_combined_price_exceeds_budget(self):
        self.assertEqual(self.submit(budget=7999), "over_budget")
        self.modify.assert_not_called()

    def test_confirmation_required(self):
        self.assertEqual(self.submit(confirmed=False), "needs_confirmation")
        self.modify.assert_not_called()

    def test_submit_both_at_budget_limit(self):
        self.assertEqual(self.submit(), "submitted")
        self.modify.assert_called_once_with(
            item_ids=["headphones", "keyboard"], new_item_ids=["black", "silent"]
        )


if __name__ == "__main__":
    unittest.main()
