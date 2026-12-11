import hashlib
import hmac
import os

def sign_payload_safe(payload: str) -> str:
    secret = os.environ["JWT_SIGNING_SECRET"].encode("utf-8")
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
