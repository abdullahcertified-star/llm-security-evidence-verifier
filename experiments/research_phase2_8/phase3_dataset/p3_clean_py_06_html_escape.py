import html

def safe_greeting(display_name: str) -> str:
    return '<p>Hello ' + html.escape(display_name) + '</p>'
