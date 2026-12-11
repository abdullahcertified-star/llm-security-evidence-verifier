import html

def render_not_found_safe(requested_path: str) -> str:
    safe_path = html.escape(requested_path, quote=True)
    return f"<html><body><h2>404 Not Found</h2><p>Path: {safe_path}</p></body></html>"
