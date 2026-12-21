import json
import uuid
from fastapi import HTTPException
from pydantic import BaseModel, Field
from app.database.store import connect, read_session, save
from app.services.replan import remove_item
from tau_bench.envs.retail.tools.modify_pending_order_items import ModifyPendingOrderItems

CATALOG = {"headphones": ("black", 30), "keyboard": ("silent", 50)}
def fixture():
    items = [{"item_id": k, "product_id": k, "price": 100} for k in CATALOG]
    return {"orders": {"B": {"user_id": "demo", "status": "pending", "items": items,
                              "payment_history": []}},
            "products": {k: {"variants": {v: {"available": True, "price": 100+d, "options": {}}}}
                         for k, (v, d) in CATALOG.items()},
            "users": {"demo": {"payment_methods": {"gift_card_1": {"source": "gift_card", "balance": 500}}}}}


class PlanInput(BaseModel):
    items: list[str] = Field(min_length=1)
    budget_cents: int = Field(ge=0)


def create_session():
    sid = uuid.uuid4().hex
    obj = dict(data=fixture(), plan=None, receipts={})
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO sessions VALUES (%s,%s)", (sid, json.dumps(obj)))
        conn.commit()
    return {"id": sid}


def inspect_session(sid: str):
    with connect() as conn, conn.cursor() as cur:
        return read_session(sid, cur)


def propose(sid: str, req: PlanInput):
    if len(set(req.items)) != len(req.items) or any(k not in CATALOG for k in req.items):
        raise HTTPException(422, "unsupported fixture items")
    with connect() as conn, conn.cursor() as cur:
        obj = read_session(sid, cur, True)
        if obj["data"]["orders"]["B"]["status"] != "pending":
            raise HTTPException(409, "order already modified")
        candidates = {k: [CATALOG[k][0], CATALOG[k][1]*100] for k in req.items}
        obj["plan"] = dict(version=(obj["plan"] or {}).get("version", 0)+1,
                           requested=req.items, candidates=candidates, budget=req.budget_cents)
        save(sid, obj, cur)
        conn.commit()
        return obj["plan"]


def revise(sid: str, item: str):
    with connect() as conn, conn.cursor() as cur:
        obj = read_session(sid, cur, True)
        if not obj["plan"] or item not in obj["plan"]["requested"] or obj["receipts"]:
            raise HTTPException(409, "no editable item")
        obj["plan"] = remove_item(obj["plan"], item)
        save(sid, obj, cur)
        conn.commit()
        return obj["plan"]


def confirm(sid: str, version: int):
    with connect() as conn, conn.cursor() as cur:
        obj = read_session(sid, cur, True)
        key = str(version)
        if key in obj["receipts"]:
            return obj["receipts"][key]
        plan = obj["plan"]
        if not plan or version != plan["version"]:
            return {"status": "needs_confirmation"}
        items = plan["requested"]
        if not items:
            return {"status": "empty_plan"}
        data = obj["data"]
        order = data["orders"]["B"]
        prices = {i["item_id"]: i["price"] for i in order["items"]}
        targets = [plan["candidates"][k][0] for k in items]
        for k, target in zip(items, targets):
            variant = data["products"][k]["variants"][target]
            if not variant["available"] or (variant["price"]-prices[k])*100 != plan["candidates"][k][1]:
                return {"status": "replan_required"}
        cost = sum(plan["candidates"][k][1] for k in items)
        if cost > plan["budget"]:
            return {"status": "over_budget"}
        outcome = ModifyPendingOrderItems.invoke(data, "B", items, targets, "gift_card_1")
        if outcome.startswith("Error:"):
            return {"status": "rejected", "detail": outcome}
        receipt = {"status": "submitted", "operation": sid + ":" + key, "delta_cents": cost}
        obj["receipts"][key] = receipt
        save(sid, obj, cur)
        conn.commit()
        return receipt
