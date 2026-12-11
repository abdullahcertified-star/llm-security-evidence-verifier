import json

def decode_event(body: str) -> dict:
    return dict(json.loads(body))
