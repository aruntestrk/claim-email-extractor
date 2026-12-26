# Claim email extractor

Turns a messy insurance claim email into a clean, checked JSON record: claim type, policy number, incident date, report date, description, amount and whether the claim was reported late.

Project 1 of my move back into development with agentic AI. I'm building it step by step in Python, with the OpenAI API, Pydantic, pytest, GitHub Actions and FastAPI. All data in this repo is made up.

## Where the work is tracked

Each user story is a GitHub issue with acceptance criteria, a main flow, alternative flows and a step checklist. Start with issue #1.

| Story | What it adds |
| --- | --- |
| #1 | Claim email to checked JSON |
| #2 | Few-shot examples and the late-report rule |
| #3 | 20-email score and cost per call |
| #4 | Block prompt injection |
| #5 | Hide personal details |
| #6 | FastAPI endpoint and 10 tests |
| #7 | Live on Vercel with README and SECURITY.md |

Code is coming, one story at a time.
