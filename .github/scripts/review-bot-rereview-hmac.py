#!/usr/bin/env python3
import hashlib
import hmac
import os
import sys

path = sys.argv[1]
secret = os.environ["WEBHOOK_SECRET"].encode()
with open(path, "rb") as fh:
    body = fh.read()
print(hmac.new(secret, body, hashlib.sha256).hexdigest())
