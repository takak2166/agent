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
- The label name equals `format('{0}:re-review', inputs.bot)` (see table above)
- `github.event.sender.login` is exactly `takak2166` (not configurable via `workflow_call` input by design)

## Reliability and observability

- **Retries:** outbound `curl` uses `--retry 2 --retry-delay 5 --retry-all-errors` for transient network errors.
- **`delivery_id`:** `<run_id>-<run_attempt>` is unique per workflow run. Receivers should treat unknown `delivery_id` as a new delivery; duplicate `delivery_id` may be ignored for idempotency.
- **Failures:** the job fails on non-2xx HTTP or exhausted retries. The re-review label is **not** removed automatically — apply the label again after fixing configuration or receiver issues.
- **Logs:** successful dispatches emit a `::notice::` with `delivery_id`, `repo`, `pr`, `label`, and HTTP status only (no URL, no response body).

## Verification (this repository)

On pull requests that touch the workflow files, CI runs `actionlint` (reusable workflow, lint workflow, and both caller dispatch workflows) and a fixed HMAC test vector (`openssl dgst` vs `python3 hmac` on the same JSON bytes). Locally:

```bash
actionlint \
  .github/workflows/review-bot-rereview.yml \
  .github/workflows/review-bot-rereview-lint.yml \
  .github/workflows/devin-rereview-dispatch.yml \
  .github/workflows/opencode-rereview-dispatch.yml
```

## Caller concurrency

Do **not** set workflow-level `concurrency` on caller dispatch workflows keyed only by PR: unrelated `labeled` events would queue behind each other and can delay a pending re-review. Serialize dispatch on the **reusable workflow** instead (it already uses `repo×PR×bot` with `cancel-in-progress: false`).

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
    if: >-
      github.event.label.name == 'devin:re-review' &&
      github.event.sender.login == 'takak2166'
    permissions: {}
    uses: takak2166/agent/.github/workflows/review-bot-rereview.yml@WORKFLOW_REF_SHA
    with:
      bot: devin
    secrets:
      webhook_url: ${{ secrets.DEVIN_REREVIEW_WEBHOOK_URL }}
      webhook_secret: ${{ secrets.DEVIN_REREVIEW_WEBHOOK_SECRET }}
```

Register repository secrets:

- `DEVIN_REREVIEW_WEBHOOK_URL`
- `DEVIN_REREVIEW_WEBHOOK_SECRET`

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
    if: >-
      github.event.label.name == 'opencode:re-review' &&
      github.event.sender.login == 'takak2166'
    permissions: {}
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
