import subprocess
def check_disk() -> str:
    out = subprocess.run(['df', '-h'], shell=False, capture_output=True, text=True)
    return out.stdout
