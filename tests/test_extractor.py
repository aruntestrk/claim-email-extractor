from datetime import date
from types import SimpleNamespace

import pytest

from extractor import extract_claim


def test_empty_email_is_rejected(monkeypatch):
    # If the model client gets created, the test fails: no API call is allowed.
    def fail_if_called():
        pytest.fail("OpenAI client was created for an empty email")

    monkeypatch.setattr("extractor.OpenAI", fail_if_called)

    with pytest.raises(ValueError, match="empty"):
        extract_claim("   \n")



def test_good_reply_returns_record(monkeypatch):
    reply = """
    {
      "claim_type": "home",
      "policy_number": "POL-88412",
      "incident_date": "2026-05-13",
      "report_date": "2026-05-14",
      "description": "A pipe burst under the kitchen sink.",
      "amount": null
    }
    """

    def fake_create(**kwargs):
        message = SimpleNamespace(content=reply)
        usage = SimpleNamespace(total_tokens=15)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    record = extract_claim("A pipe burst in my kitchen.")

    assert record.claim_type == "home"
    assert record.policy_number == "POL-88412"
    assert record.incident_date == date(2026, 5, 13)
    assert record.amount is None


def test_null_required_field_is_not_retried(monkeypatch):
    reply = """
    {
      "claim_type": "home",
      "policy_number": null,
      "incident_date": "2026-05-13",
      "report_date": "2026-05-14",
      "description": "A pipe burst under the kitchen sink.",
      "amount": null
    }
    """
    calls = []

    def fake_create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content=reply)
        usage = SimpleNamespace(total_tokens=15)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    with pytest.raises(ValueError, match="policy_number"):
        extract_claim("A pipe burst in my kitchen.")

    assert len(calls) == 1
