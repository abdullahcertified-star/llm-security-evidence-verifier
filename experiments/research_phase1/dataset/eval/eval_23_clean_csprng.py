import secrets

def generate_reset_token_safe() -> str:
    return secrets.token_urlsafe(32)
