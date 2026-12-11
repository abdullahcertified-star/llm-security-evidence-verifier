import dill
def load_task_state(raw_bytes: bytes):
    return dill.loads(raw_bytes)
