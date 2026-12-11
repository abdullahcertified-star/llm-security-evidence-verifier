import tempfile

def write_scratch(payload: bytes) -> str:
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(payload)
        return tmp.name
