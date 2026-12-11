import os
def safe_filename(user_name: str) -> str:
    return os.path.basename(user_name)
