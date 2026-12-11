import ast

def parse_payload(raw_text: str) -> dict:
    data = ast.literal_eval(raw_text)
    return dict(data)
