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

- **Retries:** outbound `curl` uses `--fail-with-body`, `--retry 2 --retry-delay 5`, and `--retry-all-errors`. Together with `--fail-with-body`, curl may retry some HTTP 4xx/5xx responses as well as connection-level failures (not only DNS/timeouts). That favors brief upstream blips; permanent misconfiguration (for example steady 401/404) still fails after retries. Receivers should remain idempotent on `delivery_id`.
- **`delivery_id`:** `<run_id>-<run_attempt>` is unique per workflow run. Receivers should treat unknown `delivery_id` as a new delivery; duplicate `delivery_id` may be ignored for idempotency.
- **Failures:** the job fails on non-2xx HTTP or exhausted retries. The re-review label is **not** removed automatically — apply the label again after fixing configuration or receiver issues.
- **Logs:** successful dispatches emit a `::notice::` with `delivery_id`, `repo`, `pr`, `label`, and HTTP status only (no URL, no response body). Failures emit a `::error::` with the same sanitized identifiers plus `curl_exit` and HTTP code. Curl stderr is never captured or printed. On failure, stderr may show a single fixed `curl_exit_class_*` token (no hostnames or URLs).

## Verification (this repository)

On pull requests that touch the workflow files, CI runs `actionlint` (reusable workflow, lint workflow, and both caller dispatch workflows), verifies curl failure-class tokens in the workflow match `.github/scripts/review-bot-rereview-sanitize.sh`, asserts the workflow does not print curl stderr or webhook secrets, runs that script’s self-tests, and checks the inline HMAC heredoc against `.github/scripts/review-bot-rereview-hmac.py` with a fixed test vector (`openssl dgst` vs `python3 -I` on the same JSON bytes). Locally:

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

If you previously registered Devin webhook secrets whose names used `REVIEW` instead of `REREVIEW`, copy the same values into `DEVIN_REREVIEW_WEBHOOK_URL` and `DEVIN_REREVIEW_WEBHOOK_SECRET`, update caller workflow `secrets:` mappings, and remove the superseded secret names when nothing else uses them. This workflow only reads the `DEVIN_REREVIEW_*` pair.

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

`X-Hub-Signature-256` is `sha256=<hex>` where `<hex>` is HMAC-SHA256 of the raw POST body bytes using the webhook secret (GitHub webhook style). The reusable workflow runs an **inline** `python3` heredoc in a `run:` step (no checkout, no `uses: ./.github/actions/...`, so caller workspaces never resolve a missing local action path).

On webhook `curl` failure, the job emits `::error::` with sanitized `curl_exit`, HTTP code, `delivery_id`, `repo`, `pr`, and `label` (same allowlist rules as success notices). Curl stderr is discarded (`2>/dev/null`); diagnostics use only the numeric exit code, a fixed `curl_exit_class_*` token (mapped from select exit codes; others → `curl_exit_class_other`), and the HTTP code from `-w '%{http_code}'`. The response temp file is removed on exit (`trap`); webhook URLs and secrets are never logged.

HTTP codes in annotations: non-digit values become `none` (failure path) or `unknown` (success path). Digit-only values are kept as-is, including `000` when curl reports no HTTP response.
