import json

def load_session_safe(raw_json: str) -> dict:
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    return data
