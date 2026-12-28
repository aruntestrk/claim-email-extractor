"""
Non-functional: cost control.

Risk:       every AI call is paid, so a bad email must not cost more than it has to.
Protection: extractor.py checks for a blank email before calling the AI, makes at
            most 2 calls, and does not retry when a detail is not in the email.
AI:         faked, so these tests are free and run on every push.
"""
from types import SimpleNamespace

import pytest

from extractor import extract_claim


def fake_model(monkeypatch, reply):
    """Make the model always send this reply. Returns the list of calls made."""
    calls = []

    def fake_create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content=reply)
        usage = SimpleNamespace(
            prompt_tokens=10, completion_tokens=5, prompt_tokens_details=None
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)
    return calls


# NF-08: a blank email costs nothing.
def test_empty_email_is_rejected(monkeypatch):
    # If the model client gets created, the test fails: no API call is allowed.
    def fail_if_called():
        pytest.fail("OpenAI client was created for an empty email")

    monkeypatch.setattr("extractor.OpenAI", fail_if_called)

    with pytest.raises(ValueError, match="empty"):
        extract_claim("   \n")


# NF-09: asking again cannot find a detail that is not in the email.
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
    calls = fake_model(monkeypatch, reply)

    with pytest.raises(ValueError, match="policy_number"):
        extract_claim("A pipe burst in my kitchen.")

    assert len(calls) == 1


# NF-10: a reply that never passes stops after one retry, not an endless loop.
def test_useless_replies_stop_after_two_calls(monkeypatch):
    calls = fake_model(monkeypatch, "Sorry, I cannot help with that.")

    with pytest.raises(ValueError, match="Could not extract"):
        extract_claim("A pipe burst in my kitchen.")

    assert len(calls) == 2
