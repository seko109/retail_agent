import unittest
from unittest.mock import patch
from app.services import orders


class ConfirmTests(unittest.TestCase):
    @patch("app.services.orders.connect")
    @patch("app.services.orders.read_session")
    @patch("app.services.orders.ModifyPendingOrderItems.invoke")
    def test_replay_skips_write(self, invoke, read, connect):
        receipt = {"status": "submitted", "operation": "demo:3"}
        read.return_value = {"receipts": {"3": receipt}}
        self.assertEqual(orders.confirm("demo", 3), receipt)
        self.assertTrue(read.call_args.args[2])
        invoke.assert_not_called()

    @patch("app.services.orders.connect")
    @patch("app.services.orders.read_session")
    @patch("app.services.orders.ModifyPendingOrderItems.invoke")
    def test_invalid_quote_skips_write(self, invoke, read, connect):
        for change in [{"available": False}, {"price": 131}]:
            data = orders.fixture()
            data["products"]["headphones"]["variants"]["black"].update(change)
            read.return_value = dict(data=data, receipts={}, plan=dict(
                version=1, requested=["headphones"], budget=8000,
                candidates={"headphones": ["black", 3000]}))
            self.assertEqual(orders.confirm("demo", 1)["status"], "replan_required")
            invoke.assert_not_called()
