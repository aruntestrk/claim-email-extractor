# Claim email extractor

Turns a messy insurance claim email into a clean, checked JSON record: claim type, policy number, incident date, report date, description, amount and whether the claim was reported late.

Project 1 of my move back into development with agentic AI. I'm building it step by step in Python, with the OpenAI API, Pydantic, pytest, GitHub Actions and FastAPI. All data in this repo is made up.

## What goes in and what comes out

- **In:** a claim email as plain text, sent to POST /extract.
- **Out:** a ClaimRecord as JSON: claim type, policy number, incident date, report date, description, amount and late_report, with names, emails and phone numbers masked.

## Try it

Live API docs: https://claim-email-extractor.vercel.app/docs

Architecture, security gates and roadmap: https://claim-email-extractor.vercel.app/architecture

`POST /extract` needs an `X-API-Key` header (the **Authorize** button in the docs). Send made-up emails only.

To run it locally, put `OPENAI_API_KEY` and `APP_API_KEY` in `.env` (see `.env.example`), then:

```bash
uv run fastapi dev api/claim_api.py
```

To deploy, or to renew the Vercel token, see [DEPLOYMENT.md](DEPLOYMENT.md).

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

Code is coming, one story at a time.
