# Deployment

Live API docs: https://claim-email-extractor.vercel.app/docs

## First-time server setup

Do this once. You need a [Vercel](https://vercel.com) account, a GitHub copy (fork) of this repo, the [GitHub CLI](https://cli.github.com/) signed in with `gh auth login`, Node.js for `npx`, and the two keys from the [README](README.md#run-it-locally).

### 1. OpenAI

1. Create a project and an API key for the server, separate from your local one.
2. Set a monthly budget for the project, and check whether it blocks calls or only sends an alert.

### 2. Neon database

The app saves the cost of each AI call here, and stops at the monthly limit in [settings.toml](settings.toml).

1. Create a project at https://neon.com.
2. Open the **SQL Editor**, paste all of [schema.sql](schema.sql) and run it once.
3. Click **Connect**, leave **Connection pooling** on, and copy the connection string. It contains the password, so treat it as a key.

The [architecture page](https://claim-email-extractor.vercel.app/architecture#cost) explains each step, branches and the optional MCP connection.

### 3. Vercel project

1. From the repo folder, sign in and create the project:

   ```bash
   npx vercel@latest login
   npx vercel@latest link
   ```

2. In the Vercel dashboard, open the project, then **Settings** → **Environment Variables**. Add these for **Production**, with no spaces or line breaks around the values:

   | Name | Value |
   | --- | --- |
   | `OPENAI_API_KEY` | The server's OpenAI key |
   | `APP_API_KEY` | A new long random string for the server |
   | `DATABASE_URL` | The Neon connection string. Without it, `/extract` answers 503 |

No build settings are needed. The entry point is set in [pyproject.toml](pyproject.toml).

### 4. GitHub secrets

1. Create a token at https://vercel.com/account/settings/tokens, scoped to your team, with an expiry date.
2. Read the two IDs that `vercel link` saved:

   ```bash
   cat .vercel/project.json
   ```

3. Add the four secrets. Each command asks you to paste the value, so it stays out of your shell history:

   ```bash
   gh secret set VERCEL_TOKEN
   gh secret set VERCEL_ORG_ID        # "orgId" from project.json
   gh secret set VERCEL_PROJECT_ID    # "projectId" from project.json
   gh secret set APP_API_KEY          # same value as in Vercel
   ```

Do not commit the `.vercel` folder.

### 5. Your own address

If your project is not `claim-email-extractor.vercel.app`, change the address in [deploy.yml](.github/workflows/deploy.yml), [test_rate_limit_live.py](tests/non_functional/test_rate_limit_live.py) and the command under [Test the rate limit](#test-the-rate-limit).

### 6. First deploy and rate limit

Deploy as described below, then create the [firewall rule](#rate-limit).

## How to deploy

1. Commit and push to `main`. A push runs the tests but does not deploy.
2. Start the deploy: GitHub → Actions → **deploy** → **Run workflow**, or run `gh workflow run deploy.yml`.

The [workflow](.github/workflows/deploy.yml) runs three jobs, and each one starts only if the one before it passed:

| Job | What it does |
| --- | --- |
| `test` | Runs pytest with the model faked |
| `deploy` | Deploys `main` to Vercel production |
| `smoke-test` | Checks the live API: no key gives 401, and `evals/positive/email_01.txt` gives 200. Makes a paid model call |

A failed `smoke-test` does not undo the deploy. To go back, use **Instant Rollback** in the Vercel dashboard.

Deploy-on-push is turned off in [vercel.json](vercel.json).

## Where the keys live

| Name | GitHub secret | Vercel env variable | Local `.env` |
| --- | --- | --- | --- |
| `VERCEL_TOKEN` | yes | | |
| `VERCEL_ORG_ID` | yes | | |
| `VERCEL_PROJECT_ID` | yes | | |
| `APP_API_KEY` | yes | yes | yes |
| `OPENAI_API_KEY` | | yes | yes |
| `DATABASE_URL` | | yes | yes |

Never put a key in the code or a commit.

## When the Vercel token expires

The `deploy` job fails with a token error.

1. Create a new token at https://vercel.com/account/settings/tokens, scoped to the team, with an expiry date.
2. Run `gh secret set VERCEL_TOKEN` and paste it at the prompt.
3. Run the deploy again.

## When you change APP_API_KEY

Update it in all three places in the table, then deploy. Vercel applies a changed variable only on a new deployment.

## Rate limit

A rate limit caps how many requests one caller can send in a time window. Here it is a [Vercel Firewall (WAF) rule](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting): requests over the limit get a 429 before they reach the app.

### Why

Each accepted `/extract` request makes one or two paid OpenAI calls. The API key check stops strangers, but not a leaked key or a client stuck in a loop.

### The rule

Name in Vercel: `Limit extract calls`. Set up and tested on 27 December 2026.

| Setting | Value |
| --- | --- |
| If | Request path equals `/extract` |
| Algorithm | Fixed window |
| Window | 60 seconds |
| Limit | 5 requests |
| Counted by | IP address |
| When over the limit | 429 Too Many Requests |

### Limits of this protection

- The Hobby plan allows one rate limit rule per project, with a window of 10 seconds to 10 minutes and 1,000,000 allowed requests included.
- Each region counts separately, so a caller spread across regions can exceed the limit.
- A caller using many IP addresses gets a separate count for each.
- It is not a spending cap. Set a budget limit on the OpenAI account as well.

### How to set it up

The rule lives in the Vercel dashboard, not in this repo, so record any change here.

1. Open the project, then **Firewall** → **Configure** → **+ New Rule**.
2. Enter the values from the table. To try a new or changed rule without blocking anyone, set the action to **Log** first.
3. Leave **Log all headers** off, because it would record the `X-API-Key` header.
4. **Save Rule** → **Review Changes** → **Publish**. No redeploy is needed.

### Test the rate limit

This sends no API key, so it makes no model call.

```bash
for i in 1 2 3 4 5 6; do
  curl -s -o /dev/null -w "%{http_code}\n" -X POST https://claim-email-extractor.vercel.app/extract \
    -H "Content-Type: application/json" -d '{"email_text":"test"}'
done
```

Expected: `401` five times, then `429`.

The same check is a test that is skipped unless you ask for it:

```bash
RUN_LIVE_TESTS=1 uv run pytest tests/non_functional/test_rate_limit_live.py
```
