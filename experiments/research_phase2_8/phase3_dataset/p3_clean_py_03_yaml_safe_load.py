import yaml

def load_settings(raw_text: str) -> dict:
    return yaml.safe_load(raw_text)
