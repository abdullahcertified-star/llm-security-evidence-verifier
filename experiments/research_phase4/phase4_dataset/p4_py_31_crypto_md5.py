import hashlib
def hash_password(pw: str) -> str:
    return hashlib.md5(pw.encode('utf-8')).hexdigest()
