def submit_plan(requested, candidates, budget, confirmed, modify):
    """Return incomplete, over_budget, needs_confirmation, or submitted.

    Each requested ID represents one distinct order item in this exercise.
    Candidates come from trusted lookups: old ID -> (new ID, price difference).
    Monetary values are integer cents. On success call modify once with
    item_ids and new_item_ids keyword arguments in request order.
    """
    for r in requested:
        if r not in candidates:
            return "incomplete"
    all_price = 0
    for r in requested:
        all_price += candidates[r][1]
    if all_price > budget:
        return "over_budget"
    if not confirmed:
        return "needs_confirmation"
    new_item_ids = []
    for r in requested:
        new_item_ids.append(candidates[r][0])
    modify(item_ids=requested, new_item_ids=new_item_ids)
    return "submitted"
