"""
Non-functional: rate limit, on the live site.

Risk:       someone floods the API, which costs money and slows it for others.
Protection: a Vercel Firewall rule allows 5 requests per 60 seconds for each IP
            address. It is a Vercel setting, not our code, so only a live test
            can check it. See DEPLOYMENT.md.
AI:         never reached: the requests carry no API key.

How to run
    RUN_LIVE_TESTS=1 uv run pytest tests/non_functional/test_rate_limit_live.py
"""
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


# NF-12: too many requests get a 429 from the firewall.
def test_live_rate_limit_returns_429():
    # The limit is 5 per fixed window. 11 requests exceed it even if a new
    # window starts halfway through (5 + 5 = 10 allowed at most).
    statuses = [post_without_key() for _ in range(11)]

    assert set(statuses) <= {401, 429}, statuses
    assert 429 in statuses, statuses
