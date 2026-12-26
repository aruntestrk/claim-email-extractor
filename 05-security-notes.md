# Security notes

Watch the OWASP Top 10 for LLMs video on Thursday 31 December first.

## The risks you handle

| Risk | Your defence | Test |
| --- | --- | --- |
| Prompt injection in the email | The email goes inside clear tags, the system prompt says it is data only, and any reply that adds fields or breaks the schema is rejected | 5 attack emails, one test each |
| Personal details reaching the model or the logs | mask_pii() swaps names, emails and phone numbers for placeholders before the call and before logging | 5 samples, one per kind of detail |
| Bad or broken output | Every reply is parsed by ClaimRecord; one retry with the error, then a clear error | Good JSON, bad JSON then retry, two failures |
| Keys in the repo | Keys live in .env and in Vercel's environment variables; only .env.example is committed | Check git before every push |
| Cost running away | Tokens and cost logged for every call | The log line per call |

## SECURITY.md to copy into the repo

```
# Security

This API turns claim emails into structured records. All data in this repo is made up.

## Prompt injection
Email text is wrapped as data and never treated as instructions. Replies must match the ClaimRecord schema; anything else is rejected. See tests/test_injection.py.

## Personal information
Names, email addresses and phone numbers are masked before the model call and before logging. See pii.py and tests/test_pii.py.

## Output checks
Every model reply is validated with Pydantic. One retry, then a clear error.

## Secrets
API keys are read from environment variables. No keys are committed.

## Known limits
Masking uses patterns and can miss unusual names. The model can still misread an email; the 20-email test set measures how often.
```
