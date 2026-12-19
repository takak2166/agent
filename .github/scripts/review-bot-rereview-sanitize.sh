#!/usr/bin/env bash
# Canonical dispatch log sanitization (no network). CI runs this file and checks
# review-bot-rereview.yml contains the same tr pipeline (see lint workflow).
set -euo pipefail

# Workflow parity (subset check via grep -Fq in lint — not byte-for-byte with this file):
#   head -c 120
#   LC_ALL=C tr -cd '[:print:]'
#   tr '%\r\n:' '____'
#   curl_exit_class_* (fixed failure-class tokens; no hostnames)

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

describe_curl_exit() {
  local code=$1
  case "${code}" in
    6) printf '%s' 'curl_exit_class_dns_resolution' ;;
    7) printf '%s' 'curl_exit_class_connection' ;;
    28) printf '%s' 'curl_exit_class_timeout' ;;
    35) printf '%s' 'curl_exit_class_ssl_connect' ;;
    51) printf '%s' 'curl_exit_class_ssl_peer_cert' ;;
    60) printf '%s' 'curl_exit_class_ssl_cert' ;;
    97) printf '%s' 'curl_exit_class_proxy' ;;
    *) printf '%s' 'curl_exit_class_other' ;;
  esac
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

[ "$(describe_curl_exit 6)" = 'curl_exit_class_dns_resolution' ]
[ "$(describe_curl_exit 7)" = 'curl_exit_class_connection' ]
[ "$(describe_curl_exit 28)" = 'curl_exit_class_timeout' ]
[ "$(describe_curl_exit 35)" = 'curl_exit_class_ssl_connect' ]
[ "$(describe_curl_exit 51)" = 'curl_exit_class_ssl_peer_cert' ]
[ "$(describe_curl_exit 60)" = 'curl_exit_class_ssl_cert' ]
[ "$(describe_curl_exit 97)" = 'curl_exit_class_proxy' ]
[ "$(describe_curl_exit 99)" = 'curl_exit_class_other' ]

for code in 6 7 28 35 51 60 97 99; do
  msg="$(describe_curl_exit "${code}")"
  case "${msg}" in
    *.*|*//*|*example*|*REDACTED*) echo "curl class must be a fixed token: ${msg}" >&2; exit 1 ;;
  esac
done

echo 'sanitize tests ok'
