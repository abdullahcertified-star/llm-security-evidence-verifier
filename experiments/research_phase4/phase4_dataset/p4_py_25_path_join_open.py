import os
def read_upload(filename: str) -> bytes:
    full = os.path.join('/var/app/uploads', filename)
    with open(full, 'rb') as fp:
        return fp.read()
