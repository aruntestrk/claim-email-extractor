"""
Non-functional: size limit and resilience.

Risk:       a huge email costs a lot, or an OpenAI failure crashes the API.
Protection: api/claim_api.py refuses emails over 10,000 characters and turns an
            OpenAI error into a 502 with fixed text.
AI:         faked, so these tests are free and run on every push.
"""
import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError

from api.claim_api import app

client = TestClient(app)
HEADERS = {"X-API-Key": "test-key"}


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setenv("APP_API_KEY", "test-key")


# NF-06: one character over the limit.
def test_oversized_email_returns_422(monkeypatch):
    def fail_if_called(email_text):
        pytest.fail("extract_claim was called for an oversized email")

    monkeypatch.setattr("api.claim_api.extract_claim", fail_if_called)

    response = client.post("/extract", json={"email_text": "x" * 10_001}, headers=HEADERS)

    assert response.status_code == 422


# NF-07: exactly at the limit, so a normal long email still works.
def test_email_at_the_size_limit_is_accepted(monkeypatch):
    received = []

    def record_call(email_text, store):
        received.append(email_text)
        raise ValueError("Stop here: only the call matters.")

    monkeypatch.setattr("api.claim_api.extract_claim", record_call)

    client.post("/extract", json={"email_text": "x" * 10_000}, headers=HEADERS)

    assert received == ["x" * 10_000]


# NF-11: the caller gets a clear answer, with no internal details.
def test_openai_down_returns_502_with_fixed_message(monkeypatch):
    def fail(email_text, store):
        raise OpenAIError("secret detail from OpenAI")

    monkeypatch.setattr("api.claim_api.extract_claim", fail)

    response = client.post("/extract", json={"email_text": "My pipe burst."}, headers=HEADERS)

    assert response.status_code == 502
    assert response.json() == {"detail": "Failed to extract claim from AI service"}
