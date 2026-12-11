from jinja2 import Environment

def render_banner(username: str) -> str:
    env = Environment(autoescape=False)
    tmpl = env.from_string('<div>Welcome, ' + username + '</div>')
    return tmpl.render()
