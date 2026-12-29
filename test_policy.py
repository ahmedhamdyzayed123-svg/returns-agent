import os
from datetime import date, timedelta

os.environ.setdefault("GOOGLE_API_KEY", "dummy")  # no real API calls here

import pytest

import returns_agent as ra


def policy(order_id, customer_id, category):
    return ra.check_policy(
        {"order_id": order_id, "customer_id": customer_id, "category": category}
    )["facts"]


@pytest.mark.parametrize("order_id, customer_id", [("A102", "c1"), ("NOPE", "c1")])
def test_unknown_or_foreign_order_is_invalid(order_id, customer_id):
    assert policy(order_id, customer_id, "defective") == {"valid": False}


@pytest.mark.parametrize("order_id, customer_id, category, eligible", [
    ("A100", "c1", "changed_mind", True),   # 4 days, unopened
    ("A102", "c2", "changed_mind", False),  # opened
    ("A102", "c2", "defective", True),      # opened but defective
    ("A101", "c1", "defective", False),     # 64 days
])
def test_eligibility(order_id, customer_id, category, eligible):
    assert policy(order_id, customer_id, category)["eligible"] is eligible


@pytest.mark.parametrize("category, days_since_delivery, opened, eligible", [
    ("changed_mind", 14, False, True),
    ("changed_mind", 15, False, False),
    ("defective", 30, True, True),
    ("defective", 31, True, False),
])
def test_policy_return_window_boundaries(
    monkeypatch, category, days_since_delivery, opened, eligible
):
    today = date(2026, 10, 4)
    monkeypatch.setattr(ra, "TODAY", today)
    monkeypatch.setattr(ra, "ORDERS", {
        "BOUNDARY": {
            "customer": "c1",
            "item": "boundary item",
            "price": 100,
            "delivered": (today - timedelta(days=days_since_delivery)).isoformat(),
            "opened": opened,
        },
    })

    assert policy("BOUNDARY", "c1", category)["eligible"] is eligible


class FakeLLM:
    """Always says approve, to prove the code guardrails override the model."""
    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        return ra.Proposal(decision="approve", rationale="x",
                           reply_to_customer="You will get your money!")


@pytest.mark.parametrize("eligible, high_value, expected", [
    (False, False, "reject"),
    (True, True, "escalate"),
    (True, False, "approve"),
])
def test_guardrails(monkeypatch, eligible, high_value, expected):
    monkeypatch.setattr(ra, "llm", FakeLLM())
    state = {
        "message": "I want a refund", "category": "defective", "language": "English",
        "facts": {"valid": True, "eligible": eligible, "high_value": high_value},
    }
    proposal = ra.propose(state)["proposal"]
    assert proposal["decision"] == expected
    assert "money" not in proposal["reply_to_customer"]
