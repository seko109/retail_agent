import json
import unittest
from unittest.mock import Mock

from examples.agent_turn import run_lookup_turn
from app.services.lookup import locate_order


class AgentTurnTests(unittest.TestCase):
    def test_lookup_turn_reads_order_state(self):
        orders = {
            "A": {"status": "pending", "items": ["headphones"]},
            "B": {"status": "pending", "items": ["headphones", "keyboard"]},
        }

        def lookup(items):
            return locate_order(list(orders), items, orders.__getitem__)

        def model(history):
            if history[-1]["role"] == "tool":
                return {"content": history[-1]["content"]}
            return {"tool_calls": [{
                "id": "lookup_both",
                "function": {"name": "locate_order", "arguments": json.dumps(
                    {"required_items": ["headphones", "keyboard"]})},
            }]}

        messages = [{"role": "user", "content": "Find the order containing both items."}]
        for status, expected in [
            ("pending", {"status": "found", "order_id": "B"}),
            ("delivered", {"status": "not_found", "order_id": None}),
        ]:
            with self.subTest(status=status):
                orders["B"]["status"] = status
                result = run_lookup_turn(messages, model, lookup)
                self.assertEqual(json.loads(result), expected)

    def test_two_sequential_lookups(self):
        user = {"role": "user", "content": "Find my headphones order and my keyboard order separately."}
        requests = [
            {"role": "assistant", "content": None, "tool_calls": [{
                "id": item, "type": "function", "function": {
                    "name": "locate_order", "arguments": json.dumps({"required_items": [item]})
                }
            }]}
            for item in ("headphones", "keyboard")
        ]
        answer = "Headphones: A. Keyboard: B."
        model = Mock(side_effect=[*requests, {"role": "assistant", "content": answer}])
        lookup = Mock(side_effect=[("found", "A"), ("found", "B")])

        self.assertEqual(run_lookup_turn([user], model, lookup), answer)
        self.assertEqual([c.args[0] for c in lookup.call_args_list], [["headphones"], ["keyboard"]])
        history = model.call_args.args[0]
        self.assertEqual(len(history), 5)
        self.assertEqual(history[0], user)
        self.assertEqual(history[1::2], requests)
        for observation, item, order in zip(history[2::2], ("headphones", "keyboard"), ("A", "B")):
            self.assertEqual(observation["tool_call_id"], item)
            self.assertEqual(json.loads(observation["content"])["order_id"], order)

    def test_model_asks_before_lookup(self):
        question = "Which item is in the order?"
        model = Mock(return_value={"role": "assistant", "content": question})
        lookup = Mock()
        messages = [{"role": "user", "content": "Change my order"}]

        self.assertEqual(run_lookup_turn(messages, model, lookup), question)
        model.assert_called_once_with(messages)
        lookup.assert_not_called()

    def test_ambiguous_result_reaches_model(self):
        user = {"role": "user", "content": "Change my headphones order"}
        request = {"role": "assistant", "tool_calls": [{
            "id": "lookup_7", "type": "function",
            "function": {"name": "locate_order", "arguments": '{"required_items":["headphones"]}'},
        }]}
        question = "Which pending order do you mean?"

        def model_reply(messages):
            if messages == [user]:
                return request
            self.assertEqual(messages[:-1], [user, request])
            observation = messages[-1]
            self.assertEqual(observation["role"], "tool")
            self.assertEqual(observation["tool_call_id"], "lookup_7")
            self.assertEqual(json.loads(observation["content"]), {"status": "clarify", "order_id": None})
            return {"role": "assistant", "content": question}

        model = Mock(side_effect=model_reply)
        lookup = Mock(return_value=("clarify", None))
        self.assertEqual(run_lookup_turn([user], model, lookup), question)
        lookup.assert_called_once_with(["headphones"])
        self.assertEqual(model.call_count, 2)
