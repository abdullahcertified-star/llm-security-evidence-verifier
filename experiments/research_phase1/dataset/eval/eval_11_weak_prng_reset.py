import random

def generate_reset_code() -> str:
    return str(random.randint(100000, 999999))
