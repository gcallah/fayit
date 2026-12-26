"""
Loading page texts from content/pages/ never overwrites an editor's work.
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..',
                                'bin'))
import seed_texts  # noqa: E402


def test_seed_keeps_pages_edited_on_site(tmp_path):
    (tmp_path / 'about.md').write_text('About, from the file.')
    (tmp_path / 'home.md').write_text('Home, from the file.')
    (tmp_path / 'new.md').write_text('A new page.')
    store = {'about': {'title': 'about', 'text': 'x',
                       'Editor': seed_texts.SEED_EDITOR},
             'home': {'title': 'home', 'text': 'Edited on the site.',
                      'Editor': 'ed@x.org'}}
    with patch('text.query.fetch_by_key', side_effect=store.get), \
         patch('text.query.update') as update, \
         patch('text.query.add') as add:
        seed_texts.seed(str(tmp_path))
    update.assert_called_once_with('about', 'About, from the file.',
                                   seed_texts.SEED_EDITOR)
    add.assert_called_once_with({'title': 'new', 'text': 'A new page.'})
