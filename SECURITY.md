# Security

This is a demo project. All data in it is made up, so please do not send real customer emails.

## What is protected, and how

| Risk | What we do | Code |
| --- | --- | --- |
| Strangers using the API | Every request needs an API key | [api/claim_api.py](api/claim_api.py) |
| Floods of requests | At most 5 requests in 60 seconds from one IP address | Vercel Firewall |
| Oversized or blank emails | Refused before the AI is called | [api/claim_api.py](api/claim_api.py) |
| Orders hidden in an email (prompt injection) | The email goes inside tags, the prompt says it is data only, and a reply with extra fields is rejected | [extractor.py](extractor.py), [prompts/few_shot.py](prompts/few_shot.py), [models/claimrecord.py](models/claimrecord.py) |
| Email addresses reaching the AI | Replaced with `[EMAIL]` before the call | [pii.py](pii.py) |
| Wrong or broken AI replies | Every reply is checked against a strict record. One retry, then a clear error | [models/claimrecord.py](models/claimrecord.py) |
| Runaway cost | Two AI calls at most for each email, and a $5 monthly limit | [usage_store.py](usage_store.py) |
| Details leaking through logs or errors | Logs hold token counts and cost. Failed extractions return fixed text | [costs.py](costs.py), [api/claim_api.py](api/claim_api.py) |
| Leaked keys | Keys live in environment variables, never in Git | [.env.example](.env.example) |

A person should review each record before acting on it.

## How it is tested

- [tests/test_injection.py](tests/test_injection.py): 5 attack emails
- [tests/test_pii.py](tests/test_pii.py): email addresses never reach the AI
- [tests/non_functional/](tests/non_functional/): the API key, size limit, cost, logs and errors

The tests run on every push and must pass before a deploy. The [architecture page](https://claim-email-extractor.vercel.app/architecture#gates) has the details.
