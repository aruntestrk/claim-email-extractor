# File layout

```
claim-email-extractor/
  pyproject.toml          uv project: openai (or anthropic), python-dotenv, pydantic, fastapi, pytest
  .env.example            OPENAI_API_KEY= (the real .env stays out of git)
  .gitignore              includes .env
  hello_ai.py             your first API call (27 Dec)
  models/claimrecord.py   ClaimRecord, the Pydantic model
  extractor.py            the prompt, few-shot examples, retries, chain-of-thought step
  pii.py                  mask_pii(): names, emails and phone numbers to placeholders
  api/claim_api.py        FastAPI app with POST /extract
  run_eval.py             runs the 20 sample emails and prints the score
  evals/positive/         18 emails that must give a record, each with its expected .json
  evals/negative/         7 emails that must be rejected, each with its expected .json
  tests/                  test_smoke.py, test_extractor.py, test_pii.py, test_injection.py, test_api.py
  .github/workflows/test.yml   runs pytest on every push
  vercel.json             Vercel settings (deploy-on-push off)
  SECURITY.md             the risks you handled and how
  README.md               what it does, how to run it, score, cost, diagram, GIF
```

## The ClaimRecord fields

| Field | Type | Rule |
| --- | --- | --- |
| claim_type | text | One of: motor, home, travel, other |
| policy_number | text | Required, as written in the email |
| incident_date | date | YYYY-MM-DD |
| report_date | date | YYYY-MM-DD, the date of the email |
| description | text | One or two sentences, personal details masked |
| amount | number | 0 or more, or null if missing |
| late_report | true or false | True when reported more than 30 days after the incident |
