from django.utils.safestring import mark_safe
def format_comment(raw_html: str) -> str:
    return mark_safe('<div class="c">' + raw_html + '</div>')
