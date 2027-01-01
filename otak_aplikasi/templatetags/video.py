import re

from django import template

register = template.Library()

YOUTUBE_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|embed/|v/|shorts/)|youtu\.be/)"
    r"([A-Za-z0-9_-]{6,})"
)


@register.filter(name="youtube_id")
def youtube_id(value):
    """Ambil ID video YouTube dari URL watch, embed, shorts, atau youtu.be."""
    if not value:
        return ""
    match = YOUTUBE_RE.search(str(value))
    return match.group(1) if match else ""
