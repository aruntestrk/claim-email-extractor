"""
Non-functional: security and privacy.

Risk:       strangers spend our OpenAI credit, or claim details leak out.
Protection: api/claim_api.py checks the X-API-Key header before anything else
            and answers errors with fixed text. extractor.py logs token counts only.
AI:         faked, so these tests are free and run on every push.
"""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.claim_api import app
from extractor import extract_claim

client = TestClient(app)
HEADERS = {"X-API-Key": "test-key"}


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setenv("APP_API_KEY", "test-key")


# NF-01 and NF-02: no key, or the wrong key.
@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
def test_missing_or_wrong_key_returns_401(monkeypatch, headers):
    def fail_if_called(email_text):
        pytest.fail("extract_claim was called without a valid key")

    monkeypatch.setattr("api.claim_api.extract_claim", fail_if_called)

    response = client.post("/extract", json={"email_text": "Hi"}, headers=headers)

    assert response.status_code == 401


# NF-03: if the server has no key set, refuse everyone rather than let everyone in.
def test_server_without_a_key_refuses_everyone(monkeypatch):
    monkeypatch.delenv("APP_API_KEY")

    response = client.post("/extract", json={"email_text": "Hi"}, headers=HEADERS)

    assert response.status_code == 401


# NF-04: the caller must never see the AI's raw reply.
def test_extraction_error_returns_fixed_message(monkeypatch):
    def raise_value_error(email_text, store):
        raise ValueError("Raw reply: POL-SECRET")

    monkeypatch.setattr("api.claim_api.extract_claim", raise_value_error)

    response = client.post("/extract", json={"email_text": "My pipe burst."}, headers=HEADERS)

    assert response.status_code == 422
    assert response.json()["detail"] == "Could not extract a valid claim record from this email"


# NF-05: logs are kept by the host, so they must not hold claim details.
def test_log_never_shows_the_email_or_the_reply(monkeypatch, capsys):
    message = SimpleNamespace(content="REPLY-SECRET")
    reply = SimpleNamespace(
        choices=[SimpleNamespace(message=message)],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, prompt_tokens_details=None),
    )
    completions = SimpleNamespace(create=lambda **kwargs: reply)
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    with pytest.raises(ValueError):
        extract_claim("EMAIL-SECRET")

    logged = "".join(capsys.readouterr())
    assert "input=10" in logged
    assert "SECRET" not in logged
