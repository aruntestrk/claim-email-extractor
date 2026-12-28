from types import SimpleNamespace

import pytest


@pytest.fixture(autouse=True)
def no_real_database(monkeypatch):
    # Empty, not deleted: load_dotenv would fill in a missing one from .env,
    # and a test must never write to the real database.
    monkeypatch.setenv("DATABASE_URL", "")

    # The API refuses to run without a store, so give it one that does nothing.
    store = SimpleNamespace(check_budget=lambda: None, save_call=lambda call, request_id: None)
    monkeypatch.setattr("api.claim_api.UsageStore", SimpleNamespace(from_env=lambda source: store))
