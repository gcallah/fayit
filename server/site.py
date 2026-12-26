"""
The journal's public web pages, rendered by Flask.

Page text lives in the journal package's text store (editable through the
API, and seeded from content/pages/ by bin/seed_texts.py); the masthead
comes from its people store. Which pages exist, and in what order they
appear in the navigation, is set by PAGES below.
"""
from flask import Blueprint, abort, render_template

import people.query as pqry
import text.query as tqry
from server.markup import safe_markdown
from text.fields import TEXT

JOURNAL_NAME = 'Fayit Insights'
TAGLINE = 'Journal of Philosophy, Theology and Society'
PUBLISHER = 'Saint Albert Institute, Fadan-Kagoma'
MOTTO = 'Advancing Knowledge, Deepening Inquiry, Transforming Society.'

# url slug: (text store title, navigation label). The home page is ''.
PAGES = {
    '': ('home', 'Home'),
    'about': ('about', 'About'),
    'submissions': ('submissions', 'Submissions'),
}
MASTHEAD_SLUG = 'masthead'
MASTHEAD_LABEL = 'Masthead'

site = Blueprint('site', __name__,
                 template_folder='templates',
                 static_folder='static',
                 static_url_path='/static')


def nav_items():
    items = [(slug, label) for slug, (_, label) in PAGES.items()]
    items.insert(1, (MASTHEAD_SLUG, MASTHEAD_LABEL))
    return items


@site.app_context_processor
def journal_context():
    return {
        'journal_name': JOURNAL_NAME,
        'tagline': TAGLINE,
        'publisher': PUBLISHER,
        'motto': MOTTO,
        'nav_items': nav_items(),
    }


def page_html(title):
    """
    The named text rendered from Markdown, or None if it isn't there.
    Editors can change these texts on the site, so the HTML is cleaned
    of anything that could run.
    """
    entry = tqry.fetch_by_key(title)
    if not entry or not entry.get(TEXT):
        return None
    return safe_markdown(entry[TEXT])


@site.route('/')
@site.route('/<slug>')
def page(slug=''):
    if slug not in PAGES:
        abort(404)
    title, label = PAGES[slug]
    return render_template('page.html', slug=slug, label=label,
                           body=page_html(title))


@site.route(f'/{MASTHEAD_SLUG}')
def masthead():
    # Only roles that have someone in them are shown.
    groups = {role: peeps for role, peeps in pqry.get_masthead().items()
              if peeps}
    return render_template('masthead.html', slug=MASTHEAD_SLUG,
                           label=MASTHEAD_LABEL, groups=groups)


@site.app_errorhandler(404)
def not_found(_err):
    return render_template('404.html', slug=None, label='Not found'), 404


@site.app_errorhandler(403)
def forbidden(_err):
    return render_template('403.html', slug=None, label='Not allowed'), 403
