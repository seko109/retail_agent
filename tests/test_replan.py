import unittest
from unittest.mock import Mock

from app.services.replan import remove_item, submit_version


class ReplanTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(version=1, requested=["headphones", "keyboard"], budget=8000,
                         candidates={"headphones": ("black", 3000), "keyboard": ("silent", 5000)})
        self.modify = Mock()

    def test_remove_keyboard(self):
        revised = remove_item(self.plan, "keyboard")
        self.assertEqual(revised, dict(version=2, requested=["headphones"], budget=8000,
                                      candidates={"headphones": ("black", 3000)}))
        self.assertEqual(self.plan["requested"], ["headphones", "keyboard"])
        self.assertIn("keyboard", self.plan["candidates"])
        self.assertEqual(self.plan["version"], 1)

    def test_old_confirmation(self):
        revised = remove_item(self.plan, "keyboard")
        self.assertEqual(submit_version(revised, 1, self.modify), "needs_confirmation")
        self.modify.assert_not_called()

    def test_new_confirmation(self):
        revised = remove_item(self.plan, "keyboard")
        self.assertEqual(submit_version(revised, 2, self.modify), "submitted")
        self.modify.assert_called_once_with(item_ids=["headphones"], new_item_ids=["black"])

    def test_confirmed_but_over_budget(self):
        self.plan["budget"] = 7999
        self.assertEqual(submit_version(self.plan, 1, self.modify), "over_budget")
        self.modify.assert_not_called()
