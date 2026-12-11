import defusedxml.ElementTree as ET
def root_name(xml_text: str) -> str:
    return ET.fromstring(xml_text).tag
