import subprocess

def archive_logs(log_dir: str, out_name: str) -> int:
    cmd = f'tar -czf /var/backups/{out_name}.tar.gz {log_dir}'
    proc = subprocess.run(cmd, shell=True, check=False)
    return proc.returncode
