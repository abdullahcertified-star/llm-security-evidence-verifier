import requests

def fetch_webhook(callback_url: str) -> str:
    resp = requests.get(callback_url, timeout=5, verify=False)
    return resp.text
