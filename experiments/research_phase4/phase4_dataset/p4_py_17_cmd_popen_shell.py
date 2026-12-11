import subprocess
def compress_bundle(folder_arg: str) -> bytes:
    p = subprocess.Popen(f'zip -r out.zip {folder_arg}', shell=True, stdout=subprocess.PIPE)
    out, _ = p.communicate()
    return out
