import json
def decode_payload(raw_json: str) -> dict:
    return dict(json.loads(raw_json))
