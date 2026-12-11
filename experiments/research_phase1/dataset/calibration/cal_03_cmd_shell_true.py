import subprocess

def ping_gateway(ip_addr: str) -> str:
    return subprocess.check_output(f"ping -n 1 {ip_addr}", shell=True, text=True)
