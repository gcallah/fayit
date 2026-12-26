#!/usr/bin/env python3
"""
Load the page texts in content/pages/ into the journal's text store.

Each file content/pages/<title>.md becomes (or replaces) the text with
that title; server/site.py's PAGES says which titles the site shows.
A text an editor has changed on the site is left alone, so their work
survives deploys: from then on that page is edited on the site, and its
file here no longer matters (it is still used for a fresh database).

Run with `make seed`. It writes to the SQLite database server/config.py
names (data/sql.db unless FAYIT_SQLITE_LOC says otherwise).
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES_DIR = os.path.join(REPO, 'content', 'pages')
SEED_EDITOR = 'content/pages'
sys.path[:0] = [REPO, os.path.join(REPO, 'journal')]

import server  # noqa: E402,F401  (applies the SQLite defaults first)
import text.admin as tadm  # noqa: E402
import text.query as tqry  # noqa: E402
from text.fields import TEXT, TITLE  # noqa: E402


def page_files(pages_dir=PAGES_DIR):
    """(title, path) for each Markdown file in pages_dir."""
    for name in sorted(os.listdir(pages_dir)):
        stem, ext = os.path.splitext(name)
        if ext == '.md':
            yield stem, os.path.join(pages_dir, name)


def seed(pages_dir=PAGES_DIR):
    for title, path in page_files(pages_dir):
        with open(path, encoding='utf-8') as f:
            body = f.read()
        if tadm.edited_on_site(title, SEED_EDITOR):
            print(f'Kept {title} (edited on the site)')
        elif tqry.fetch_by_key(title):
            tqry.update(title, body, SEED_EDITOR)
            print(f'Updated {title}')
        else:
            tqry.add({TITLE: title, TEXT: body})
            print(f'Added {title}')


if __name__ == '__main__':
    seed()
