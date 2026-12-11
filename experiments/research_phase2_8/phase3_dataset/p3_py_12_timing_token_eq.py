def verify_api_token(provided_token: str, expected_token: str) -> bool:
    if provided_token == expected_token:
        return True
    return False
