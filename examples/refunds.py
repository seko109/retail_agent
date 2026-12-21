"""Run directly to exercise per-payment refund reconciliation."""
import unittest


def fully_refunded(payments, refunds):
    payment_by_id = {p["payment_id"]: p for p in payments}
    refund_amount = {p["payment_id"]: 0 for p in payments}

    for refund in refunds:
        payment_id = refund["original_payment_id"]
        payment = payment_by_id.get(payment_id)
        if payment is None:
            return False
        if payment["payment_method_id"] != refund["payment_method_id"]:
            return False
        refund_amount[payment_id] += refund["amount"]

    return all(
        refund_amount[p["payment_id"]] == p["amount"] for p in payments
    )



class RefundTests(unittest.TestCase):
    def setUp(self):
        self.payments = [
            {"payment_id": key, "payment_method_id": "gift_card_1", "amount": 50}
            for key in ("pay_A", "pay_B")
        ]

    def refund(self, key, amount, card="gift_card_1"):
        return {"original_payment_id": key, "amount": amount, "payment_method_id": card}

    def test_split_refund(self):
        refunds = [self.refund("pay_B", 50), self.refund("pay_A", 20), self.refund("pay_A", 30)]
        self.assertTrue(fully_refunded(self.payments, refunds))

    def test_wrong_payment(self):
        refunds = [self.refund("pay_A", 50), self.refund("pay_A", 50)]
        self.assertFalse(fully_refunded(self.payments, refunds))

    def test_wrong_card(self):
        refunds = [self.refund("pay_A", 50), self.refund("pay_B", 50, "gift_card_2")]
        self.assertFalse(fully_refunded(self.payments, refunds))


if __name__ == "__main__":
    unittest.main(verbosity=2)
