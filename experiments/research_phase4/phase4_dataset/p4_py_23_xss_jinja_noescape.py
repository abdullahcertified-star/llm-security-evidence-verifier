from jinja2 import Environment
def email_preview(greeting: str) -> str:
    env = Environment(autoescape=False)
    return env.from_string('<p>' + greeting + '</p>').render()
