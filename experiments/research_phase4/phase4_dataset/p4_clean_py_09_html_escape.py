import html
def render_bio(bio: str) -> str:
    return '<p>' + html.escape(bio) + '</p>'
