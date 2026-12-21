from unittest.mock import Mock, patch

from app.services import replan as practice_replan


def revised(plan, confirmed_version, modify):
    if plan["version"] != confirmed_version:
        return "needs_confirmation"
    return practice_replan.submit_plan(
        plan["requested"], plan["candidates"], plan["budget"], True, modify
    )


if __name__ == "__main__":
    for budget in (7999, 8000):
        plan = {"version": 2, "requested": ["headphones", "keyboard"],
                "candidates": {"headphones": ("black", 3000), "keyboard": ("silent", 5000)},
                "budget": budget}
        for label, submit in [("workspace", practice_replan.submit_version), ("revised", revised)]:
            modify = Mock()
            with patch.object(practice_replan, "submit_plan", wraps=practice_replan.submit_plan) as check:
                result = submit(plan, 2, modify)
            print(f"{budget=} {label}: {result=} submit_plan={check.call_count} modify={modify.call_count}")
