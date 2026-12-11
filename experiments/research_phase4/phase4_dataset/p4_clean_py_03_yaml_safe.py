import yaml
def load_manifest(raw: str) -> dict:
    return dict(yaml.safe_load(raw) or {})
