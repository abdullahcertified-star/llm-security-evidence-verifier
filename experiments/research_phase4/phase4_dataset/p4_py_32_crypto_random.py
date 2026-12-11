import random
def generate_api_key() -> str:
    alphabet = 'abcdef0123456789'
    return ''.join(random.choice(alphabet) for _ in range(32))
