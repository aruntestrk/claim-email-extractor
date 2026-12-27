# README outline for the repo

Write it on Saturday 2 January, and add the live link on Sunday 3 January.

1. **Title and one line:** Claim email extractor: turns a messy claim email into a checked JSON record.
2. **Live demo:** the Vercel /docs link, and a short GIF of trying POST /extract there.
3. **Diagram:** email, mask, prompt, model, check, record.
4. **How to run it:** uv sync, copy .env.example to .env, uv run fastapi dev api/claim_api.py, then open /docs.
5. **How to test it:** uv run pytest, and uv run python run_eval.py for the score.
6. **Results:** the 20-email score and the cost per email.
7. **Security:** 3 lines, with a link to SECURITY.md.
8. **What I'd do next:** one or two lines.
