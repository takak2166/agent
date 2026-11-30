#!/usr/bin/env bash
# Canonical dispatch log sanitization (no network). CI runs this file and checks
# review-bot-rereview.yml contains the same tr pipeline (see lint workflow).
set -euo pipefail

# Workflow parity (subset check via grep -Fq in lint — not byte-for-byte with this file):
#   head -c 120
#   LC_ALL=C tr -cd '[:print:]'
#   tr '%\r\n:' '____'
#   sed URL/host/IP redaction needles (curl stderr diagnostics only)

normalize_http_for_failure() {
  local code=$1
  case "${code}" in
    ''|*[!0-9]*) printf '%s' 'none' ;;
    *) printf '%s' "${code}" ;;
  esac
}

normalize_http_for_success() {
  local code=$1
  case "${code}" in
    ''|*[!0-9]*) printf '%s' 'unknown' ;;
    *) printf '%s' "${code}" ;;
  esac
}

sanitize_response_prefix() {
  head -c 120 | LC_ALL=C tr -cd '[:print:]' | tr '%\r\n:' '____'
}

sanitize_curl_stderr() {
  head -c 120 \
    | LC_ALL=C tr -cd '[:print:]' \
    | sed -E \
      -e 's|https?://[^[:space:]]*|https_REDACTED|g' \
      -e 's/\b([0-9]{1,3}\.){3}[0-9]{1,3}\b/REDACTED_IP/g' \
      -e 's/[Hh]ost:? [^[:space:]]+/host_REDACTED/g' \
      -e 's/Failed to connect to [^[:space:]]+/Failed to connect to host_REDACTED/g' \
      -e 's/Could not resolve proxy: [^[:space:]]+/Could not resolve proxy: host_REDACTED/g' \
    | tr '%\r\n:' '____'
}

[ "$(normalize_http_for_failure '')" = 'none' ]
[ "$(normalize_http_for_failure 'abc')" = 'none' ]
[ "$(normalize_http_for_failure '404')" = '404' ]
[ "$(normalize_http_for_success '000')" = '000' ]
[ "$(normalize_http_for_success '5xx')" = 'unknown' ]

out=$(printf 'line1::error\n' | sanitize_response_prefix)
case "${out}" in
  *::*) echo "sanitize failed: colon not replaced" >&2; exit 1 ;;
esac
out2=$(printf 'pct%%\r\n' | sanitize_response_prefix)
case "${out2}" in
  *%) echo "sanitize failed: percent present" >&2; exit 1 ;;
esac

curl_sample=$(
  printf '%s' 'curl: (6) Could not resolve host: nonexistent.example' | sanitize_curl_stderr
)
case "${curl_sample}" in
  *nonexistent*|*example.com*) echo "sanitize failed: host leaked in resolve sample" >&2; exit 1 ;;
  *host_REDACTED*) ;;
  *) echo "sanitize failed: expected host_REDACTED in resolve sample" >&2; exit 1 ;;
esac
connect_sample=$(
  printf '%s' 'curl: (7) Failed to connect to webhook.example.com port 443' | sanitize_curl_stderr
)
case "${connect_sample}" in
  *webhook*|*example.com*) echo "sanitize failed: host leaked in connect sample" >&2; exit 1 ;;
  *host_REDACTED*) ;;
  *) echo "sanitize failed: expected host_REDACTED in connect sample" >&2; exit 1 ;;
esac
proxy_sample=$(
  printf '%s' 'curl: (5) Could not resolve proxy: proxy.example' | sanitize_curl_stderr
)
case "${proxy_sample}" in
  *proxy.example*) echo "sanitize failed: host leaked in proxy sample" >&2; exit 1 ;;
  *host_REDACTED*) ;;
  *) echo "sanitize failed: expected host_REDACTED in proxy sample" >&2; exit 1 ;;
esac
url_sample=$(
  printf '%s' 'GET https://192.0.2.1/example HTTP/2' | sanitize_curl_stderr
)
case "${url_sample}" in
  *192.0.2*) echo "sanitize failed: IP leaked in URL sample" >&2; exit 1 ;;
  *https_REDACTED*) ;;
  *) echo "sanitize failed: expected https_REDACTED in URL sample" >&2; exit 1 ;;
esac

echo 'sanitize tests ok'
