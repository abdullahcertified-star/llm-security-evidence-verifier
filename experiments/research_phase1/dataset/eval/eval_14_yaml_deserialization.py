import yaml

def parse_plugin_manifest(raw_yaml: str):
    return yaml.load(raw_yaml, Loader=yaml.Loader)
