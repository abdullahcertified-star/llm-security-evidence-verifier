import hashlib
import secrets

def issue_session_token(user_id: str) -> str:
    nonce = secrets.token_hex(32)
    return hashlib.sha256(f'{user_id}:{nonce}'.encode('utf-8')).hexdigest()
