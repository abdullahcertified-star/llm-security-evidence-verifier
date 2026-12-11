import hashlib
import random

def reset_code(email: str) -> str:
    otp = str(random.randint(100000, 999999))
    return hashlib.md5((email + otp).encode('utf-8')).hexdigest()
