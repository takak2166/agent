#!/usr/bin/env python3
"""Compute HMAC-SHA256 hex digest for a payload file (WEBHOOK_SECRET in env)."""
import hashlib
import hmac
import os
import sys


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: compute_webhook_hmac.py <payload-file>", file=sys.stderr)
        raise SystemExit(2)
    secret = os.environ.get("WEBHOOK_SECRET", "")
    if not secret:
        print("WEBHOOK_SECRET is empty", file=sys.stderr)
        raise SystemExit(1)
    path = sys.argv[1]
    with open(path, "rb") as fh:
        body = fh.read()
    print(hmac.new(secret.encode(), body, hashlib.sha256).hexdigest())


if __name__ == "__main__":
    main()