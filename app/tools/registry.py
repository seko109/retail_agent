from langchain_core.tools import tool
from app.services.orders import inspect_session, propose, revise, PlanInput
from app.services.lookup import locate_order
from app.tools.policy import policy

def session_tools(sid):
    @tool
    def lookup(items: list[str]) -> dict:
        """Locate pending order by its original product IDs, headphones or keyboard."""
        orders = inspect_session(sid)["data"]["orders"]
        def details(k):
            return {"status": orders[k]["status"], "items": [i["item_id"] for i in orders[k]["items"]]}
        status, order = locate_order(orders, items, details)
        return {"status": status, "order_id": order}
    @tool
    def quote(items: list[str], budget_cents: int) -> dict:
        """Prepare a quote for specified product IDs, with the user's budget in cents."""
        return propose(sid, PlanInput(items=items, budget_cents=budget_cents))
    @tool
    def remove(item: str) -> dict:
        """Remove a product from the current proposal and invalidate the old confirmation."""
        return revise(sid, item)
    return [lookup, policy, quote, remove]
