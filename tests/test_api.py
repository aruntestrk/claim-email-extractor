import pytest
from fastapi.testclient import TestClient

from api.claim_api import app
from models.claimrecord import ClaimRecord

client = TestClient(app)
HEADERS = {"X-API-Key": "test-key"}


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    # A fake key, so the tests never depend on .env (CI has none).
    monkeypatch.setenv("APP_API_KEY", "test-key")


def test_good_email_returns_200(monkeypatch):
    record = ClaimRecord(
        claim_type="motor",
        policy_number="POL-99104",
        incident_date="2026-06-01",
        report_date="2026-06-02",
        description="Rear-ended at a red light.",
        amount=1450,
        late_report=False,
    )
    # Patch the name claim_api looks up, so no paid call is made.
    monkeypatch.setattr("api.claim_api.extract_claim", lambda email_text: record)

    response = client.post("/extract", json={"email_text": "My car was rear-ended."}, headers=HEADERS)

    assert response.status_code == 200
    assert response.json() == record.model_dump(mode="json")


@pytest.mark.parametrize("body", [{"email_text": "  \n "}, {}])
def test_empty_or_missing_email_returns_422(monkeypatch, body):
    def fail_if_called(email_text):
        pytest.fail("extract_claim was called for an empty or missing email")

    monkeypatch.setattr("api.claim_api.extract_claim", fail_if_called)

    response = client.post("/extract", json=body, headers=HEADERS)

    assert response.status_code == 422


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
def test_missing_or_wrong_key_returns_401(monkeypatch, headers):
    def fail_if_called(email_text):
        pytest.fail("extract_claim was called without a valid key")

    monkeypatch.setattr("api.claim_api.extract_claim", fail_if_called)

    response = client.post("/extract", json={"email_text": "Hi"}, headers=headers)

    assert response.status_code == 401


def test_architecture_page_is_public():
    response = client.get("/architecture")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_oversized_email_returns_422(monkeypatch):
    def fail_if_called(email_text):
        pytest.fail("extract_claim was called for an oversized email")

    monkeypatch.setattr("api.claim_api.extract_claim", fail_if_called)

    response = client.post("/extract", json={"email_text": "x" * 10_001}, headers=HEADERS)

    assert response.status_code == 422


def test_extraction_error_returns_fixed_message(monkeypatch):
    def raise_value_error(email_text):
        raise ValueError("Raw reply: POL-SECRET")

    monkeypatch.setattr("api.claim_api.extract_claim", raise_value_error)

    response = client.post("/extract", json={"email_text": "My pipe burst."}, headers=HEADERS)

    assert response.status_code == 422
    assert response.json()["detail"] == "Could not extract a valid claim record from this email"
