import requests

def fetch_remote_avatar(avatar_url: str) -> bytes:
    resp = requests.get(avatar_url, timeout=5)
    return resp.content
