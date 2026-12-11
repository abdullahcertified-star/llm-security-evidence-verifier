import xml.dom.minidom as minidom

def parse_invoice(xml_body: str) -> str:
    doc = minidom.parseString(xml_body)
    return doc.documentElement.tagName
