import hashlib
def etag_checksum(blob: bytes) -> str:
    return hashlib.new('md5', blob, usedforsecurity=False).hexdigest()
