from tau_bench.envs.retail.tools.cancel_pending_order import CancelPendingOrder
cancel = CancelPendingOrder.invoke

card = {"balance": 20}
order = {"user_id": "u1", "status": "pending", "payment_history": [
    {"transaction_type": "payment", "payment_method_id": "gift_card_1", "amount": 100}
]}
data = {"orders": {"#1": order}, "users": {"u1": {"payment_methods": {"gift_card_1": card}}}}

try:
    cancel(data, "#1", "ordered by mistake")
    raise TimeoutError("reply lost after cancellation")
except TimeoutError as exc:
    print("Caller saw:", exc)
    order["payment_history"] = [p for p in order["payment_history"] if p["transaction_type"] != "refund"]
    # Exercise: reconcile the outcome here before deciding what to tell the user.
    refunds = [p for p in order["payment_history"] if p["transaction_type"] == "refund"]

    if order["status"] != "cancelled":
        reply = "Order #1: cancellation outcome needs verification."
    elif (
        len(refunds) == 1
        and refunds[0]["amount"] == 100
        and refunds[0]["payment_method_id"] == "gift_card_1"
    ):
        reply = "Order #1 was cancelled and 100 was refunded to gift_card_1."
    else:
        reply = "Order #1 was cancelled. The refund needs verification."

print("Caller reports:", reply)
print("Order:", order["status"], "| Balance:", card["balance"])
print("Refund count:", sum(p["transaction_type"] == "refund" for p in order["payment_history"]))
