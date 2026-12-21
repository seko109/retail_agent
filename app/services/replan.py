from app.services.plan import submit_plan


def remove_item(plan, item_id):
    """Return a new plan with the requested item removed and version incremented.

    Keep the budget and the cached candidates for the remaining items.
    """
    remaining_items = [r for r in plan["requested"] if r != item_id]
    remaining_candidates = {r: candidate for r, candidate in plan["candidates"].items()
                            if r != item_id}
    return {"version": plan["version"] + 1, "requested": remaining_items, "candidates":
            remaining_candidates, "budget": plan["budget"]}


def submit_version(plan, confirmed_version, modify):
    if plan["version"] != confirmed_version:
        return "needs_confirmation"

    return submit_plan(
        plan["requested"], plan["candidates"], plan["budget"], True, modify
    )
