import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

from catalog.text_utils import normalize_math_layout

register = template.Library()

IMG_RE = re.compile(r'\[\[img:(/media/[^\]]+)\]\]')


@register.filter
def qtext(value):
    """Lay out question text, escape it, and turn image markers into <img> tags."""
    if value is None:
        return ''
    html = escape(normalize_math_layout(str(value)))
    html = IMG_RE.sub(
        r'<img src="\1" alt="تصویر سوال" class="q-inline-img">',
        html,
    )
    return mark_safe(html)
