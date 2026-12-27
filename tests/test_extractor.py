import json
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
      "amount": null,
      "late_report": false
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
    assert record.late_report is False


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


def fake_model(monkeypatch, report_date, late_report):
    """Make the model always send this reply. Returns the list of calls made."""
    reply = f"""
    {{
      "claim_type": "home",
      "policy_number": "POL-88412",
      "incident_date": "2026-03-01",
      "report_date": "{report_date}",
      "description": "A pipe burst under the kitchen sink.",
      "amount": null,
      "late_report": {late_report}
    }}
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
    return calls


def test_claim_reported_after_31_days_is_late(monkeypatch):
    fake_model(monkeypatch, report_date="2026-04-01", late_report="true")

    assert extract_claim("A pipe burst in my kitchen.").late_report is True


def test_claim_reported_after_30_days_is_on_time(monkeypatch):
    fake_model(monkeypatch, report_date="2026-03-31", late_report="false")

    assert extract_claim("A pipe burst in my kitchen.").late_report is False


def test_wrong_late_report_is_rejected_after_one_retry(monkeypatch):
    # 31 days is late, but the model says it is not, both times.
    calls = fake_model(monkeypatch, report_date="2026-04-01", late_report="false")

    with pytest.raises(ValueError, match="Could not extract"):
        extract_claim("A pipe burst in my kitchen.")

    assert len(calls) == 2


def test_null_late_report_is_rejected(monkeypatch):
    # Both dates are required, so the answer is always known: null is wrong.
    fake_model(monkeypatch, report_date="2026-04-01", late_report="null")

    with pytest.raises(ValueError, match="Could not extract"):
        extract_claim("A pipe burst in my kitchen.")


def test_bad_reply_then_good_reply_returns_record(monkeypatch):
    # 31 days is late. The model gets it wrong first, then corrects itself.
    good = {
        "claim_type": "home",
        "policy_number": "POL-88412",
        "incident_date": "2026-03-01",
        "report_date": "2026-04-01",
        "description": "A pipe burst under the kitchen sink.",
        "amount": None,
        "late_report": True,
    }
    bad = good | {"late_report": False}
    replies = [json.dumps(bad), json.dumps(good)]
    calls = []

    def fake_create(**kwargs):
        message = SimpleNamespace(content=replies[len(calls)])
        calls.append(kwargs)
        usage = SimpleNamespace(total_tokens=15)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    record = extract_claim("A pipe burst in my kitchen.")

    assert record.late_report is True
    assert len(calls) == 2
    # The second call must tell the model what was wrong.
    assert "late_report must be true" in calls[1]["messages"][-1]["content"]
