# Claim email extractor

Turns a messy insurance claim email into a clean, checked JSON record: claim type, policy number, incident date, report date, description, amount and whether it was reported late (more than 30 days after the incident).

Project 1 of my move back into development with agentic AI. I'm building it step by step in Python, with the OpenAI API, Pydantic, pytest, GitHub Actions and FastAPI. All data in this repo is made up.

New here? Start with the [knowledge transfer document](docs/KNOWLEDGE_TRANSFER.md).

## What goes in and what comes out

- **In:** a claim email as plain text, up to 10,000 characters, sent to `POST /extract`.
- **Out:** a ClaimRecord as JSON: claim type, policy number, incident date, report date, description, amount and whether it was reported late (more than 30 days after the incident).

Example, from [evals/positive/email_01.txt](evals/positive/email_01.txt) (the description wording varies):

```json
{
  "claim_type": "motor",
  "policy_number": "POL-99104",
  "incident_date": "2026-06-01",
  "report_date": "2026-06-02",
  "description": "The car was rear-ended at a red light.",
  "amount": 1450.0,
  "late_report": false
}
```

Only `amount` can be empty. An email with no policy number or date, such as [evals/negative/neg_06.txt](evals/negative/neg_06.txt), gets a 422.

| Status | Meaning |
| --- | --- |
| 200 | A checked record |
| 401 | Missing or wrong `X-API-Key` |
| 422 | Blank or too long email, or no valid record could be extracted |
| 429 | More than 5 requests in 60 seconds from one IP address (live site only) |
| 502 | The call to OpenAI failed |

Not built yet: masking of personal details, prompt injection defence and cost logging. Send made-up emails only.

## Try it

Live API docs: https://claim-email-extractor.vercel.app/docs

Architecture, security gates and roadmap: https://claim-email-extractor.vercel.app/architecture

`POST /extract` needs an `X-API-Key` header (the **Authorize** button in the docs).

## How the API key works

This is static API key authentication: one shared secret sent in the `X-API-Key` header. It is not OAuth 2.0 or JWT.

| Part | What is used |
| --- | --- |
| Reading the header | FastAPI's `APIKeyHeader` security scheme, used as a dependency |
| Checking the key | `secrets.compare_digest`, a constant-time comparison that resists timing attacks |
| Missing setting | If `APP_API_KEY` is not set, every request is rejected |
| In transit | Encrypted by HTTPS (TLS) on the live site. Local `http://` is not encrypted |
| At rest | An environment variable on Vercel, a secret on GitHub, plain text in your local `.env` |
| Creating a key | `secrets.token_urlsafe(32)`: 32 random bytes written as URL-safe text |

The app does not encrypt or hash the key: it compares what was sent with the stored value. A key identifies an application, not a person, and does not expire by itself. To change it, see [DEPLOYMENT.md](DEPLOYMENT.md#when-you-change-app_api_key).

## Run it locally

You need [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/getting-started/installation/) and an [OpenAI API key](https://platform.openai.com/api-keys) with access to the model named in [extractor.py](extractor.py). uv installs Python 3.15 for you.

1. Get the code and install the dependencies:

   ```bash
   git clone https://github.com/aruntestrk/claim-email-extractor.git
   cd claim-email-extractor
   uv sync
   ```

2. Create your `.env` file:

   ```bash
   cp .env.example .env
   ```

3. Fill in both keys in `.env`:

   | Key | What it is | Where it comes from |
   | --- | --- | --- |
   | `OPENAI_API_KEY` | Pays for the model calls | OpenAI dashboard, **API keys** |
   | `APP_API_KEY` | The password callers send to your API | Make your own with the command below |

   ```bash
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   `.env` is ignored by Git. Never commit it.

4. Start the API:

   ```bash
   uv run fastapi dev api/claim_api.py
   ```

5. Open http://127.0.0.1:8000/docs, click **Authorize**, enter your `APP_API_KEY`, then try `POST /extract`. This makes a paid model call.

To run one email without the API:

```bash
uv run python extractor.py evals/positive/email_01.txt
```

## Run the tests

The [testing handbook](https://claim-email-extractor.vercel.app/architecture#testing) explains why we test and how to run every kind, step by step.

```bash
uv run pytest
```

The model is faked, so the tests are free and need no keys. [tests/non_functional/](tests/non_functional/) covers security, privacy, cost, limits and failures; the cases are on the [architecture page](https://claim-email-extractor.vercel.app/architecture#non-functional). One test calls the live site and is skipped unless you ask for it: see [DEPLOYMENT.md](DEPLOYMENT.md#test-the-rate-limit).

## Accuracy score

**25 of 25** test emails fully right on 28 December 2026 (target: 23).

- [evals/positive/](evals/positive/): 18 emails that must give a record. Every field must match except the description, whose wording varies.
- [evals/negative/](evals/negative/): 7 emails that must be rejected, such as a claim with no policy number.

Each email has its expected result in a `.json` file next to it. The emails are short and made up, so real ones may score lower.

```bash
uv run python run_eval.py
```

This uses the real model and makes about 25 paid calls, so it is run by hand after a prompt or model change. The method, the prompt comparison and every test case, including the negative ones, are in the [evals section of the architecture page](https://claim-email-extractor.vercel.app/architecture#evals).

## Deploy it

[DEPLOYMENT.md](DEPLOYMENT.md) covers the server setup (Vercel, GitHub secrets, firewall rate limit) and each deploy after that.

## Where the work is tracked

Each user story is a GitHub issue with acceptance criteria, a main flow, alternative flows and a step checklist. Start with issue #1.

| Story | What it adds |
| --- | --- |
| #1 | Claim email to checked JSON |
| #8 | MVP: POST /extract live on Vercel |
| #2 | Few-shot examples and the late-report rule |
| #3 | 20-email score and cost per call |
| #4 | Block prompt injection |
| #5 | Hide personal details |
| #6 | 10 tests |
| #7 | README, SECURITY.md and CV line |

## Planning documents


| File | What it holds |
| --- | --- |
| 01-build-guide.md | Every day from 27 Dec to 3 Jan: tasks, hours, what is done by tonight, and the build steps |
| 02-topics-to-refresh.md | The course sections and free videos to watch, with links and when |
| 03-file-layout.md | The repo's folders and files, and what each one does |
| 04-test-set.md | How to write the 20 sample emails and their expected records, with 3 examples |
| 05-security-notes.md | The risks you handle and a SECURITY.md to fill in |
| 06-readme-outline.md | The sections your repo's README needs |
| 08-definition-of-done.md | The checklist for the Sunday 3 January check, plus both quizzes |
| 09-user-story-1.md | The first user story: acceptance criteria, flows and steps |

## Plan and repo rules

Planned from Sunday 27 December 2026 to Sunday 3 January 2027 (about 44 hours). Commits on at least 4 different days, tests green in GitHub Actions, and no keys in the repo (only .env.example).
