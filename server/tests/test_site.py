"""
Tests for the public web pages.
"""
from http import HTTPStatus
from unittest.mock import patch

import pytest

from server.endpoints import app
import server.site as site

TEST_BODY = '# Welcome\n\nFirst *issue* soon.'


@pytest.fixture
def client():
    app.config['TESTING'] = True
    return app.test_client()


@pytest.mark.parametrize('slug', list(site.PAGES))
def test_pages_render(client, slug):
    resp = client.get(f'/{slug}')
    assert resp.status_code == HTTPStatus.OK
    assert site.JOURNAL_NAME in resp.text


@patch('text.query.fetch_by_key', return_value={'text': TEST_BODY})
def test_page_renders_markdown(_fetch, client):
    resp = client.get('/about')
    assert '<h1>Welcome</h1>' in resp.text
    assert '<em>issue</em>' in resp.text


@patch('text.query.fetch_by_key', return_value=None)
def test_missing_text_says_coming_soon(_fetch, client):
    resp = client.get('/submissions')
    assert resp.status_code == HTTPStatus.OK
    assert 'coming soon' in resp.text


@patch('people.query.get_masthead',
       return_value={'Editor': [{'name': 'A. Editor', 'bio': 'Bio.'}],
                     'Junior Editor': []})
def test_masthead_lists_filled_roles(_mast, client):
    resp = client.get('/masthead')
    assert resp.status_code == HTTPStatus.OK
    assert 'A. Editor' in resp.text
    assert 'Junior Editor' not in resp.text


def test_nav_links_every_page(client):
    resp = client.get('/')
    for slug, _label in site.nav_items():
        assert f'href="/{slug}"' in resp.text


def test_unknown_page_404(client):
    resp = client.get('/no-such-page')
    assert resp.status_code == HTTPStatus.NOT_FOUND
    assert 'Page not found' in resp.text


def test_api_docs_moved(client):
    assert client.get('/api/').status_code == HTTPStatus.OK


def test_crests_shown_and_served(client):
    page = client.get('/').text
    for name in ('university-of-jos', 'st-albert-institute',
                 'veritas-university'):
        path = f'/static/images/{name}.png'
        assert path in page
        assert client.get(path).status_code == HTTPStatus.OK
