import hashlib
import hmac

JWT_SIGNING_SECRET = "prod-jwt-signing-key-99887766"

def sign_payload(payload: str) -> str:
    return hmac.new(JWT_SIGNING_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
