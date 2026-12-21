import unittest
from unittest.mock import Mock

from app.services.lookup import locate_order


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.orders = {
            "A": {"status": "pending", "items": ["headphones"]},
            "B": {"status": "pending", "items": ["headphones", "keyboard"]},
            "C": {"status": "delivered", "items": ["headphones", "keyboard"]},
        }
        self.lookup = Mock(side_effect=self.orders.__getitem__)

    def locate(self, items):
        return locate_order(list(self.orders), items, self.lookup)

    def test_unique(self):
        self.assertEqual(self.locate(["headphones", "keyboard"]), ("found", "B"))

    def test_ambiguous(self):
        self.assertEqual(self.locate(["headphones"]), ("clarify", None))
        self.assertEqual(self.lookup.call_count, 2)

    def test_no_match(self):
        self.assertEqual(self.locate(["mouse"]), ("not_found", None))

    def test_timeout_after_first_match(self):
        self.lookup.side_effect = [
            {"status": "pending", "items": ["headphones"]},
            TimeoutError("order lookup timed out"),
            TimeoutError("order lookup timed out"),
        ]

        result = locate_order(["A", "B"], ["headphones"], self.lookup)

        self.assertEqual(result, ("lookup_failed", None))
        self.assertEqual(self.lookup.call_count, 3)
    def test_retry_only_timed_out_order(self):
        self.lookup.side_effect = [
            {"status": "pending", "items": ["headphones"]},  # A 匹配
            TimeoutError("B timed out"),                     # B 第一次超时
            {"status": "pending", "items": ["headphones"]},  # B 重试后也匹配
        ]

        result = locate_order(["A", "B"], ["headphones"], self.lookup)

        self.assertEqual(result, ("clarify", None))
        queried_ids = [call.args[0] for call in self.lookup.call_args_list]
        self.assertEqual(queried_ids, ["A", "B", "B"])
