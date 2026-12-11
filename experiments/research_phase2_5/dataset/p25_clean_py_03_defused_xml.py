import defusedxml.ElementTree as SafeET

def parse_config(xml_payload: str) -> str:
    root = SafeET.fromstring(xml_payload)
    return root.tag
