# Knowledge transfer: claim email extractor

Start here if you are new to the project. An insurance claim email goes in as text, and a checked JSON record comes out. All data is made up.

## Read in this order

1. [README](../README.md): what it does, the API key, and local setup.
2. The diagram below, then the [architecture page](https://claim-email-extractor.vercel.app/architecture): security gates, production concerns, design decisions and roadmap.
3. [The code](#code-map).
4. [DEPLOYMENT](../DEPLOYMENT.md): server setup, deploys, secrets and the rate limit.

## Links

| What | Where |
| --- | --- |
| Source code | https://github.com/aruntestrk/claim-email-extractor |
| Live API docs | https://claim-email-extractor.vercel.app/docs |
| Architecture page | https://claim-email-extractor.vercel.app/architecture |
| Testing handbook | https://claim-email-extractor.vercel.app/architecture#testing |
| Evals and test cases | https://claim-email-extractor.vercel.app/architecture#evals |
| Masking personal details | https://claim-email-extractor.vercel.app/architecture#masking |
| Prompt injection defence | https://claim-email-extractor.vercel.app/architecture#injection |
| Prompting techniques | https://claim-email-extractor.vercel.app/architecture#prompting |
| Cost control: diagram, setup, questions | https://claim-email-extractor.vercel.app/architecture#cost |
| User stories | https://github.com/aruntestrk/claim-email-extractor/issues |
| Test and deploy runs | https://github.com/aruntestrk/claim-email-extractor/actions |
| Hosting, logs, firewall | https://vercel.com/dashboard (needs project access) |
| Cost database | https://console.neon.tech (needs project access) |
| Model keys and budget | https://platform.openai.com (needs project access) |

## Architecture

```mermaid
flowchart LR
    C[Client] -->|POST /extract + X-API-Key| F[Vercel Firewall<br>rate limit]
    F -->|429| C
    F --> A[FastAPI<br>key and input checks]
    A -->|401 or 422| C
    A --> E[extractor.py]
    E <-->|1. month's total<br>3. save the cost| N[(Neon Postgres)]
    E <-->|2. prompt and reply| O[OpenAI]
    E --> V[ClaimRecord<br>schema check]
    V -->|200 or 422| C
    E -->|502 or 503| C
```

If the reply fails the schema check, it is sent back to the model once. There is no retry when a required value is null. The budget is checked before each call, and the cost is saved after it, even for a bad reply.

## Code map

| File | What it does |
| --- | --- |
| [api/claim_api.py](../api/claim_api.py) | The endpoint, key check, input limits and error codes |
| [extractor.py](../extractor.py) | Wraps the email in tags, calls the model, validates and retries |
| [pii.py](../pii.py) | Replaces email addresses with `[EMAIL]` before the model call |
| [costs.py](../costs.py) | Turns token counts into a cost |
| [usage_store.py](../usage_store.py) | The budget check and the saving; the only file that talks to the database |
| [settings.toml](../settings.toml) | The monthly limit and the prices |
| [schema.sql](../schema.sql) | The `ai_calls` table |
| [cost_report.py](../cost_report.py) | Shows the spending |
| [prompts/](../prompts/) | The prompt: `few_shot.py` is used by the app, `one_shot.py` is for comparison |
| [prompting_practice/](../prompting_practice/README.md) | Study scripts for chain-of-thought and persona prompts. The app does not use them |
| [models/claimrecord.py](../models/claimrecord.py) | The record every reply must match; extra fields are rejected |
| [tests/](../tests/) | Functional tests with the model faked |
| [tests/test_injection.py](../tests/test_injection.py) | The 5 attack emails in `tests/attack_emails/`, with the model faked. `test_injection_live.py` tries them on the real model |
| [tests/non_functional/](../tests/non_functional/) | Security, privacy, cost, size limit, resilience and the opt-in live rate limit test |
| [evals/positive/](../evals/positive/) | 18 made-up emails that must give a record, each with its expected `.json` |
| [evals/negative/](../evals/negative/) | 7 made-up emails that must be rejected, each with its expected `.json` |
| [run_eval.py](../run_eval.py) | Scores the real model on the 25 emails |
| [.github/workflows/](../.github/workflows/) | Tests on every push, and the manual deploy |

## Daily commands

| Task | Command |
| --- | --- |
| Install | `uv sync` |
| Run the API | `uv run fastapi dev api/claim_api.py` |
| Run the tests | `uv run pytest` |
| Score the AI (about 25 paid calls) | `uv run python run_eval.py` |
| Try the prompting scripts (paid, not in the cost report) | `uv run python prompting_practice/auto_cot.py` |
| Try the attack emails on the real AI (at least 5 paid calls) | `RUN_INJECTION_TESTS=1 uv run pytest tests/test_injection_live.py` |
| See the spending (free) | `uv run python cost_report.py` |
| Test the live rate limit | `RUN_LIVE_TESTS=1 uv run pytest tests/non_functional/test_rate_limit_live.py` |
| Deploy | `gh workflow run deploy.yml` |

## Known gaps

- Only email addresses are masked before the model call. Names and phone numbers still reach the model.
- The prompt injection defence lowers the risk but cannot remove it. A wrong amount is still a valid number, so a person must review each record.
- The monthly limit can be passed by a few calls made at the same moment, and prices are updated by hand.
- The accuracy score covers only 25 short, made-up emails.
- No timeout set on the model call.
- A failed smoke test does not roll back the deploy.

## Project documents

| Document | What it holds |
| --- | --- |
| [01-build-guide.md](../01-build-guide.md) | The day-by-day plan |
| [02-topics-to-refresh.md](../02-topics-to-refresh.md) | Course sections and videos |
| [03-file-layout.md](../03-file-layout.md) | The planned file layout and record fields |
| [04-test-set.md](../04-test-set.md) | How to write the sample emails |
| [05-security-notes.md](../05-security-notes.md) | Risks and the SECURITY.md draft |
| [06-readme-outline.md](../06-readme-outline.md) | What the README needs |
| [08-definition-of-done.md](../08-definition-of-done.md) | The final checklist and quizzes |
| [09-user-story-1.md](../09-user-story-1.md) | Story 1: flows and steps |
