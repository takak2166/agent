# Review bot re-review dispatch (reusable workflow)

Consumer repositories call the reusable workflow in `takak2166/agent` when a maintainer adds a bot-specific re-review label on a pull request. The workflow does not check out PR code; it only forwards a small JSON payload to a signed webhook.

Pin `uses` to a **full commit SHA** on `main` after this workflow is merged (replace `WORKFLOW_REF_SHA` below).

## Labels and bots

| Bot | Label |
|-----|-------|
| Devin | `devin:re-review` |
| OpenCode | `opencode:re-review` |

Dispatch runs only when:

- The event is `pull_request_target` with `action == labeled`
- The label matches the `bot` input
- `github.event.sender.login` is `takak2166`

## Devin (caller workflow)

Place in the consumer repository (for example `.github/workflows/devin-rereview-dispatch.yml`):

```yaml
name: devin-rereview-dispatch

on:
  pull_request_target:
    types: [labeled]

permissions: {}

jobs:
  dispatch:
    uses: takak2166/agent/.github/workflows/review-bot-rereview.yml@WORKFLOW_REF_SHA
    with:
      bot: devin
    secrets:
      webhook_url: ${{ secrets.DEVIN_REVIEW_WEBHOOK_URL }}
      webhook_secret: ${{ secrets.DEVIN_REVIEW_WEBHOOK_SECRET }}
```

Register repository secrets:

- `DEVIN_REVIEW_WEBHOOK_URL`
- `DEVIN_REVIEW_WEBHOOK_SECRET`

## OpenCode (caller workflow)

OpenCode dispatch is intended for **public** repositories only (the workflow file and docs live in a public repo). Do not commit private infrastructure details into caller workflows.

```yaml
name: opencode-rereview-dispatch

on:
  pull_request_target:
    types: [labeled]

permissions: {}

jobs:
  dispatch:
    uses: takak2166/agent/.github/workflows/review-bot-rereview.yml@WORKFLOW_REF_SHA
    with:
      bot: opencode
    secrets:
      webhook_url: ${{ secrets.OPENCODE_REREVIEW_WEBHOOK_URL }}
      webhook_secret: ${{ secrets.OPENCODE_REREVIEW_WEBHOOK_SECRET }}
```

Register repository secrets:

- `OPENCODE_REREVIEW_WEBHOOK_URL`
- `OPENCODE_REREVIEW_WEBHOOK_SECRET`

## Payload and signature

POST body (JSON):

```json
{
  "repo": "owner/name",
  "pr": 123,
  "label": "devin:re-review",
  "delivery_id": "<run_id>-<run_attempt>"
}
```

`X-Hub-Signature-256` is `sha256=<hex>` where `<hex>` is HMAC-SHA256 of the raw POST body bytes using the webhook secret (GitHub webhook style). The reusable workflow computes the MAC with `python3` `hmac` so the secret is not passed on the command line.