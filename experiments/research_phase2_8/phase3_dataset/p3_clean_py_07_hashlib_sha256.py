import hashlib

def digest_record(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()
