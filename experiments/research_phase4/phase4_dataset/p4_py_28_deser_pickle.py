import pickle
def restore_cache(blob: bytes) -> object:
    return pickle.loads(blob)
