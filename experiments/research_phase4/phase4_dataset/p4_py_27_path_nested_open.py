import os
def load_dataset_shard(shard_id: str) -> str:
    def _resolve(name: str) -> str:
        return os.path.join('/opt/shards', name)
    with open(_resolve(shard_id), 'r', encoding='utf-8') as f:
        return f.read()
