import os

def compress_log_bundle(bundle_name: str) -> int:
    return os.system("tar -czf /tmp/" + bundle_name + ".tar.gz /var/log/app")
