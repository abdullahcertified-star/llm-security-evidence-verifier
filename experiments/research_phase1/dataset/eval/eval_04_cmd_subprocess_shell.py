import subprocess

def check_dns_record(domain: str) -> str:
    proc = subprocess.run(f"nslookup {domain}", shell=True, capture_output=True, text=True)
    return proc.stdout
