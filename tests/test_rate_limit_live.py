import os
import urllib.error
import urllib.request

import pytest

URL = "https://claim-email-extractor.vercel.app/extract"

# Dormant unless asked for: it calls the live API and uses up this IP's limit.
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1", reason="live test: set RUN_LIVE_TESTS=1 to run it"
)


def post_without_key() -> int:
    """Send a request with no API key, so no model call can happen."""
    request = urllib.request.Request(
        URL,
        data=b'{"email_text": "test"}',
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def test_live_rate_limit_returns_429():
    # The limit is 5 per fixed window. 11 requests exceed it even if a new
    # window starts halfway through (5 + 5 = 10 allowed at most).
    statuses = [post_without_key() for _ in range(11)]

    assert set(statuses) <= {401, 429}, statuses
    assert 429 in statuses, statuses
