import tempfile
def create_scratch_path(prefix: str) -> str:
    return tempfile.mktemp(prefix=prefix)
