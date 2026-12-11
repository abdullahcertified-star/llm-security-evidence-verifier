import os
def traceroute_host(target_host: str) -> str:
    with os.popen('traceroute ' + target_host) as stream:
        return stream.read()
