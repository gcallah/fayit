#!/usr/bin/env python3
"""
Add a manuscript, from a Markdown file, to the journal's manuscripts.

    bin/add_manuscript.py paper.md --author "Name <email>" [--author ...]
        [--abstract "..."]

The title is the file's first '# ' heading; the heading and the byline
line under it are dropped from the text. The abstract is optional.
Authors are added to the people store as Authors.
A manuscript whose title is already there is skipped. Pass '-' as the
file to read standard input (as bin/deploy.sh-style SSH pipes do).
"""
import argparse
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [REPO, os.path.join(REPO, 'journal')]

import server  # noqa: E402,F401  (Fayit's settings first)
from backendcore.common.constants import EMAIL  # noqa: E402
import manuscripts.core.query as mqry  # noqa: E402
from manuscripts.core.fields import (ABSTRACT, AUTHORS, TITLE,  # noqa: E402
                                     WCOUNT)
from manuscripts.core.add_form import TEXT_ENTRY  # noqa: E402
from people.fields import NAME  # noqa: E402

AUTHOR_RE = re.compile(r'^\s*(?P<name>[^<]+?)\s*(?:<(?P<email>[^>]*)>)?\s*$')


def parse_author(text):
    m = AUTHOR_RE.match(text)
    if not m:
        raise argparse.ArgumentTypeError(f'Bad author: {text!r}')
    return {NAME: m['name'], EMAIL: (m['email'] or '').strip().lower()}


def split_markdown(md):
    """(title, text without its title and byline)."""
    lines = md.splitlines()
    title, start = None, 0
    for i, line in enumerate(lines):
        if line.startswith('# '):
            title, start = line[2:].strip(), i + 1
            break
    if title is None:
        raise ValueError('No "# Title" heading in the manuscript.')
    rest = lines[start:]
    while rest and not rest[0].strip():
        rest.pop(0)
    # A byline: one short paragraph straight after the title.
    if rest and len(rest[0]) < 120 and (len(rest) < 2 or not rest[1].strip()):
        rest.pop(0)
    return title, '\n'.join(rest).strip() + '\n'


def already_there(title):
    return any(m.get(TITLE) == title for m in mqry.fetch_dict().values())


def add(md, authors, abstract=None):
    title, text = split_markdown(md)
    if already_there(title):
        print(f'Already there: {title}')
        return None
    manu_id = mqry.add({
        TITLE: title,
        AUTHORS: authors,
        ABSTRACT: abstract or '',
        TEXT_ENTRY: text,
        WCOUNT: len(text.split()),
    })
    print(f'Added {title} ({manu_id})')
    return manu_id


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('file')
    parser.add_argument('--author', action='append', type=parse_author,
                        required=True)
    parser.add_argument('--abstract')
    args = parser.parse_args()
    if args.file == '-':
        md = sys.stdin.read()
    else:
        with open(args.file, encoding='utf-8') as f:
            md = f.read()
    add(md, args.author, args.abstract)


if __name__ == '__main__':
    main()
