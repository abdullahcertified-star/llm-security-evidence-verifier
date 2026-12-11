import secrets
def mint_session_id() -> str:
    return secrets.token_urlsafe(32)
