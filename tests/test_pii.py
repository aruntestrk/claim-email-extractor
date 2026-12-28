"""Personal details must be hidden before an email reaches the AI."""

import json
import time
from types import SimpleNamespace

import pytest

from extractor import extract_claim
from pii import mask_pii


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Write to jane@example.com please", "Write to [EMAIL] please"),
        ("It is jane.doe+claims@mail.example.com.au.", "It is [EMAIL]."),  # keeps the full stop
        ("From: Jane <JANE_99@Example.COM>", "From: Jane <[EMAIL]>"),
        ("a@example.com or b@example.org", "[EMAIL] or [EMAIL]"),
    ],
)
def test_email_address_is_masked(text, expected):
    assert mask_pii(text) == expected


def test_claim_details_are_not_changed():
    text = "Policy POL-51002, 2026-07-01, $1,250.50. We met @ 5.30 at the shop."
    assert mask_pii(text) == text


def test_longest_allowed_email_is_quick():
    # A careless pattern can take very long on text that almost matches.
    start = time.perf_counter()
    mask_pii("a" * 10_000)
    mask_pii("a@" + "b." * 5_000)
    assert time.perf_counter() - start < 1


def test_the_ai_never_sees_the_address(monkeypatch):
    calls = []
    # The first reply is unusable, so this also checks what the retry sends.
    good = {
        "claim_type": "home",
        "policy_number": "POL-51002",
        "incident_date": "2026-07-01",
        "report_date": "2026-07-02",
        "description": "A storm broke the fence.",
        "amount": 1250,
        "late_report": False,
    }
    replies = ["not JSON", json.dumps(good)]

    def fake_create(**kwargs):
        message = SimpleNamespace(content=replies[len(calls)])
        calls.append(json.dumps(kwargs["messages"]))
        usage = SimpleNamespace(
            prompt_tokens=10, completion_tokens=5, prompt_tokens_details=None
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    record = extract_claim("A storm broke my fence. Reply to mia.clark@example.com")

    assert record.amount == 1250
    assert len(calls) == 2
    for sent in calls:
        assert "mia.clark@example.com" not in sent
        assert "[EMAIL]" in sent
