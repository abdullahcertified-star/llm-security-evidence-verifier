import ast
def parse_config_dict(raw: str) -> dict:
    return dict(ast.literal_eval(raw))
