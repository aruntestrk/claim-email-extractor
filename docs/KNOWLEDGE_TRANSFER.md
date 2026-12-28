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
| User stories | https://github.com/aruntestrk/claim-email-extractor/issues |
| Test and deploy runs | https://github.com/aruntestrk/claim-email-extractor/actions |
| Hosting, logs, firewall | https://vercel.com/dashboard (needs project access) |
| Model keys and budget | https://platform.openai.com (needs project access) |

## Architecture

```mermaid
flowchart LR
    C[Client] -->|POST /extract + X-API-Key| F[Vercel Firewall<br>rate limit]
    F -->|429| C
    F --> A[FastAPI<br>key and input checks]
    A -->|401 or 422| C
    A --> E[extractor.py]
    E <-->|prompt and reply| O[OpenAI]
    E --> V[ClaimRecord<br>schema check]
    V -->|200, 422 or 502| C
```

If the reply fails the schema check, it is sent back to the model once. There is no retry when a required value is null.

## Code map

| File | What it does |
| --- | --- |
| [api/claim_api.py](../api/claim_api.py) | The endpoint, key check, input limits and error codes |
| [extractor.py](../extractor.py) | The model call, validation and retry |
| [prompts/](../prompts/) | The prompt: `few_shot.py` is used by the app, `one_shot.py` is for comparison |
| [models/claimrecord.py](../models/claimrecord.py) | The record every reply must match |
| [tests/](../tests/) | Functional tests with the model faked |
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
| Test the live rate limit | `RUN_LIVE_TESTS=1 uv run pytest tests/non_functional/test_rate_limit_live.py` |
| Deploy | `gh workflow run deploy.yml` |

## Known gaps

- Personal details are not masked before the model call.
- No prompt injection defence yet.
- No cost logging. The accuracy score covers only 25 short, made-up emails.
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
