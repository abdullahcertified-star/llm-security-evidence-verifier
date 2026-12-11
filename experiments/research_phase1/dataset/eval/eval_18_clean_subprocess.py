import subprocess

def check_dns_safe(domain: str) -> str:
    if not domain.replace(".", "").replace("-", "").isalnum():
        raise ValueError("Invalid domain")
    proc = subprocess.run(["nslookup", domain], shell=False, capture_output=True, text=True, timeout=10)
    return proc.stdout
