"""
Turning Markdown that people type (page texts, manuscripts) into HTML
that is safe to show.
"""
import nh3
from markdown import markdown

# Markdown output that survives cleaning: footnotes need their ids,
# classes and in-page links; nothing that runs scripts is kept.
CLEAN_ATTRS = {
    '*': {'class', 'id', 'title'},
    'a': {'href'},
    'img': {'src', 'alt'},
    'td': {'align'},
    'th': {'align'},
}


def safe_markdown(text):
    """Render Markdown, removing any HTML that could run."""
    html = markdown(text or '', extensions=['extra', 'smarty', 'sane_lists'])
    return nh3.clean(html, attributes=CLEAN_ATTRS)
