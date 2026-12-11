from jinja2 import Environment
def render_msg(msg: str) -> str:
    env = Environment(autoescape=True)
    return env.from_string('<div>{{ m }}</div>').render(m=msg)
