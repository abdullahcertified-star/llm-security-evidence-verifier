import subprocess

def list_backups() -> str:
    res = subprocess.run(['ls', '-la', '/var/backups'], shell=False, capture_output=True, text=True)
    return res.stdout
