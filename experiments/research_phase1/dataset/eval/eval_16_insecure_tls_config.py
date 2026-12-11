import requests

DEBUG_MODE = True

def post_internal_metric(endpoint: str, data: dict) -> int:
    resp = requests.post(endpoint, json=data, verify=False, timeout=5)
    return resp.status_code
