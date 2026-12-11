import yaml

def parse_job_manifest(raw_yaml: str) -> dict:
    cfg = yaml.load(raw_yaml, Loader=yaml.Loader)
    return dict(cfg)
