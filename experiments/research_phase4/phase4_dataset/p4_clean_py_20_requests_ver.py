import requests
def check_health() -> int:
    return requests.get('https://status.example.org/health', verify=True, timeout=5).status_code
