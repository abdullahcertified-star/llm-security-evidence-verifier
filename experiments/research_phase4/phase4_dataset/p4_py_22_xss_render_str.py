from flask import render_template_string
def profile_card(bio_text: str) -> str:
    return render_template_string('<section>' + bio_text + '</section>')
