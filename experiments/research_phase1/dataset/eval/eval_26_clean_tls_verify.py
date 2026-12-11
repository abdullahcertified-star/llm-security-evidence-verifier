import requests

ALLOWED_HOSTS = {"metrics.internal.local"}

def post_internal_metric_safe(host: str, data: dict) -> int:
    if host not in ALLOWED_HOSTS:
        raise ValueError("Host not allowlisted")
    resp = requests.post(f"https://{host}/ingest", json=data, verify=True, timeout=5)
    return resp.status_code
