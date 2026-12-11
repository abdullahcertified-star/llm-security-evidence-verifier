import base64
import pickle

def load_session_cookie(cookie_b64: str):
    raw = base64.b64decode(cookie_b64)
    return pickle.loads(raw)
