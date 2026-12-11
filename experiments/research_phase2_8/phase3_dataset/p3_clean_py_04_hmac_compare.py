import hmac

def verify_hmac(sig_a: str, sig_b: str) -> bool:
    return hmac.compare_digest(sig_a, sig_b)
