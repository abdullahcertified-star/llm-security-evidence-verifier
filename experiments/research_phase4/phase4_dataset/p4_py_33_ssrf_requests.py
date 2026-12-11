import requests
def trigger_callback(hook_url: str) -> int:
    r = requests.get(hook_url, timeout=4)
    return r.status_code
