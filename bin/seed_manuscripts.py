#!/usr/bin/env python3
"""
Add the demo manuscripts listed in content/manuscripts/manuscripts.json
(each a Markdown file and its authors). Ones already there, by title,
are left alone. Run by `make seed`.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_manuscript import add, REPO  # noqa: E402

MANU_DIR = os.path.join(REPO, 'content', 'manuscripts')
MANIFEST = os.path.join(MANU_DIR, 'manuscripts.json')


def seed(manifest=MANIFEST):
    with open(manifest, encoding='utf-8') as f:
        entries = json.load(f)
    for entry in entries:
        path = os.path.join(os.path.dirname(manifest), entry['file'])
        with open(path, encoding='utf-8') as f:
            add(f.read(), entry['authors'], entry.get('abstract'))


if __name__ == '__main__':
    seed()
