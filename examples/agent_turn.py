import json


def run_lookup_turn(messages, model, lookup):
    """执行订单查询工具调用，直到模型回复用户，最多调用模型 5 次。"""
    history = list(messages)

    for _ in range(5):
        reply = model(history)
        tool_calls = reply.get("tool_calls")

        # 模型已经有话可以直接告诉用户，例如追问订单信息。
        if not tool_calls:
            return reply["content"]

        # 一条模型回复可能包含多个工具请求，回复本身只记一次。
        history.append(reply)

        for call in tool_calls:
            args = json.loads(call["function"]["arguments"])
            status, order_id = lookup(args["required_items"])

            tool_message = {
                "role": "tool",
                "tool_call_id": call["id"],
                "content": json.dumps({
                    "status": status,
                    "order_id": order_id,
                }),
            }
            history.append(tool_message)

        # 工具结果已加入 history，下一轮模型会看到它们。

    raise RuntimeError("达到模型调用次数上限")
