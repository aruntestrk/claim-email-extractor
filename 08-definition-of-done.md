# Definition of done

Checked on Sunday 3 January at 7 PM, against your GitHub repo. Partly done counts as not done, and a failed item is due by Monday 4 January at 9 PM.

## Sunday 27 December

- [ ] uv, VS Code and your API key are set up, with the key only in .env
- [ ] A Python script calls the model and prints the reply and the tokens used
- [ ] The claim-email-extractor repo is on GitHub with one passing test and a green GitHub Actions check

## Project 1

Production first:

- [ ] Every reply is checked by a Pydantic ClaimRecord model, with a retry when it fails
- [ ] POST /extract is live on Vercel, with the key only in Vercel's environment variables

Then added to the live version, one story at a time:

- [ ] Few-shot examples and a chain-of-thought step for the late-report rule are in the prompt
- [ ] 20 made-up claim emails and their expected records are in samples/
- [ ] At least 18 of the 20 sample emails come out fully right, and the score is in the README
- [ ] Each call's tokens and cost are logged
- [ ] 5 prompt-injection emails are blocked, each with a test
- [ ] Names, emails and phone numbers are masked before the model and the logs see them
- [ ] At least 10 tests pass in GitHub Actions, with the AI faked
- [ ] README with a diagram, a demo GIF and the live link, plus SECURITY.md and a CV line

## Every week

- [ ] Commits on at least 4 different days
- [ ] README with a screenshot or demo GIF
- [ ] GitHub Actions green on the last commit
- [ ] No keys in the repo, only .env.example
- [ ] You answer 3 questions on how it works, without notes

## Refresh quiz answers

1. Zero-shot, one-shot, few-shot: what's the difference? How many worked examples the prompt includes: none, one, or a few.
2. When does chain-of-thought help? When the answer needs reasoning steps, such as a date rule. Ask for the steps, then keep only the final answer.
3. What is a persona prompt for? Setting a role, such as a careful claims officer, so tone and judgement fit the task.
4. Why check the model's JSON with Pydantic? The model can return wrong types or missing fields. Pydantic catches it so you can retry or fail clearly.
5. What are ChatML and the LLaMA-2 INST format? Ways of marking system, user and assistant turns in the raw text a model is trained on.

## Project quiz (Sunday check)

1. Walk through what happens to one email from the request to the record.
   - A good answer: Mask personal details, build the prompt with examples, call the model, parse with Pydantic, retry once on failure, log tokens and cost, return the record.
2. Show one injection email and explain how it's stopped.
   - A good answer: The email is wrapped as data, the system prompt says to ignore instructions inside it, and any reply that breaks the schema is rejected; a test proves it.
3. How do you know the extractor is good enough?
   - A good answer: The 20-email test set and its score, rerun after every change.
