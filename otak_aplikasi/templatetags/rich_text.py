import html

from django import template
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

import nh3

register = template.Library()

ALLOWED_TAGS = {
    "p", "br", "hr", "strong", "b", "em", "i", "u", "s", "sub", "sup",
    "ul", "ol", "li", "blockquote", "pre", "code",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "a", "img", "figure", "figcaption",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title", "target"},
    "img": {"src", "alt", "title", "width", "height"},
    "th": {"colspan", "rowspan", "scope"},
    "td": {"colspan", "rowspan"},
    "blockquote": {"cite"},
}

ALLOWED_SCHEMES = {"http", "https", "mailto"}


@register.filter(name="rich_text")
def rich_text(value):
    """Render admin rich text with an allowlist; unsafe markup is removed."""
    if not value:
        return ""
    cleaned = nh3.clean(
        str(value),
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_SCHEMES,
        link_rel="noopener noreferrer",
    )
    return mark_safe(cleaned)


@register.filter(name="excerpt")
def excerpt(value, words=25):
    """Plain-text summary: strip markup, decode entities, collapse whitespace."""
    if not value:
        return ""
    text = strip_tags(str(value))
    text = html.unescape(text)
    text = " ".join(text.split())
    if not text:
        return ""
    try:
        limit = max(1, int(words))
    except (TypeError, ValueError):
        limit = 25
    parts = text.split(" ")
    if len(parts) <= limit:
        return text
    return " ".join(parts[:limit]).rstrip(".,;:") + "…"
