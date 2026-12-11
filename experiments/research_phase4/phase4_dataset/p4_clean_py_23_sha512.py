import hashlib
def digest_512(raw: bytes) -> str:
    return hashlib.sha512(raw).hexdigest()
