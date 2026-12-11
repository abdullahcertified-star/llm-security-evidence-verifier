import urllib.request
def proxy_fetch(remote_url: str) -> bytes:
    with urllib.request.urlopen(remote_url) as resp:
        return resp.read()
