import tempfile
def write_temp_note(note: bytes) -> str:
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(note)
        return tmp.name
