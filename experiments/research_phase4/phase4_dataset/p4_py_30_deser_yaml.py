import yaml
def read_pipeline_cfg(text: str) -> dict:
    return yaml.load(text, Loader=yaml.UnsafeLoader)
