# Project 1, user story 1: claim email to checked JSON

## User story
As a claims officer, I want to paste a claim email and get back a clean, checked JSON record, so that I don't have to read and retype every email by hand.

## Acceptance criteria
- A normal claim email returns JSON with claim type, policy number, incident date, report date, description and amount.
- Every reply is checked by a Pydantic ClaimRecord model.
- A failed check retries once; a second failure returns a clear error, not a crash.
- An empty email returns a clear error without calling the model.
- The API key lives only in .env, never in Git.
- At least 3 tests pass in GitHub Actions, with the AI faked.

## Main flow
1. Run the script with an email file.
2. Check the email isn't empty.
3. Build a prompt listing the fields, asking for JSON only.
4. Call the model via the OpenAI API.
5. Parse the reply with ClaimRecord.
6. Print the record and tokens used.

## Alternative flows
- A1 empty email: stop at step 2, no API call.
- A2 reply fails the check: send the error back once, ask for a fixed reply.
- A3 second failure: return "Could not extract a valid record" plus the raw reply.
- A4 field missing: model returns null; optional fields allow null.
- A5 API error or no key: stop with a clear message.

## Out of scope
Chain-of-thought, injection defence, PII masking, cost logging, FastAPI, Vercel (later stories).

## Steps (together)
| Step | What | Tools | Piyush refresh | Time |
|---|---|---|---|---|
| 1 | Machine setup | Python 3.15, uv, VS Code, Git | none | 30m |
| 2 | API key in .env | OpenAI account, python-dotenv | S15 Configuring Your OpenAI Account | 20m |
| 3 | First API call, print reply + tokens | openai | S15 Invoking OpenAI APIs with Python | 45m |
| 4 | Repo, one passing test, GitHub Actions | GitHub, pytest | none | 1h |
| 5 | JSON-only prompt | VS Code | S16 zero/few-shot | 1h |
| 6 | ClaimRecord + one retry | pydantic | S20 Enforcing Structured Outputs with Pydantic | 1h15 |
| 7 | 3 samples, 3 faked tests, README, push | pytest, Git | none | 1h15 |

Total about 6 hours.
