def locate_order(order_ids, required_items, get_details):
    """Return (status, order_id) using this user's order IDs and a read-only tool.

    Match pending orders containing all required items. Status is 'found'
    for one match, 'clarify' for several, or 'not_found' for zero.
    Return None as the order ID unless exactly one matches.
    """
    matching_order_ids = []
    for order_id in order_ids:
        for attempt in range(2):
            try:
                details = get_details(order_id)
            except TimeoutError:
                if attempt == 1:
                    return "lookup_failed", None
            else:
                break
        if details["status"] == "pending" and all(item in details["items"] for item in required_items):
            matching_order_ids.append(order_id)
            if len(matching_order_ids) > 1:
                break
    if not matching_order_ids:
        return "not_found", None
    elif len(matching_order_ids) == 1:
        return "found", matching_order_ids[0]
    return "clarify", None
