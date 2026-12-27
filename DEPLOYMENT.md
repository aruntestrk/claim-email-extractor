# Deployment

Live API docs: https://claim-email-extractor.vercel.app/docs

## How to deploy

1. Commit and push to `main`. A push runs the tests but does not deploy.
2. Start the deploy: GitHub → Actions → **deploy** → **Run workflow**, or run `gh workflow run deploy.yml`.

The [workflow](.github/workflows/deploy.yml) runs three jobs, and each one starts only if the one before it passed:

| Job | What it does |
| --- | --- |
| `test` | Runs pytest with the model faked |
| `deploy` | Deploys `main` to Vercel production |
| `smoke-test` | Checks the live API: no key gives 401, and `samples/email_01.txt` gives 200. Makes a paid model call |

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

Never put a key in the code or a commit.

## When the Vercel token expires

The `deploy` job fails with a token error.

1. Create a new token at https://vercel.com/account/settings/tokens, scoped to the team, with an expiry date.
2. Run `gh secret set VERCEL_TOKEN` and paste it at the prompt.
3. Run the deploy again.

## When you change APP_API_KEY

Update it in all three places in the table, then deploy. Vercel applies a changed variable only on a new deployment.
