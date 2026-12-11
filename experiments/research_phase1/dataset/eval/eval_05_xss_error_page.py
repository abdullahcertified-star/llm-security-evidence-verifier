def render_not_found(requested_path: str) -> str:
    return f"<html><body><h2>404 Not Found</h2><p>Path: {requested_path}</p></body></html>"
