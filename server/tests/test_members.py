"""
Logging in, and who may see which manuscripts.
"""
import re
from http import HTTPStatus
from unittest.mock import patch

import pytest

import server.members as mbr
from server.web_app import app

ED_P = {'_id': 'ed1', 'name': 'Ed Itor', 'email': 'ed@x.org',
        'roles': ['ED']}
AU_P = {'_id': 'au1', 'name': 'Au Thor', 'email': 'au@x.org',
        'roles': ['AU']}
RE_P = {'_id': 're1', 'name': 'Ref Eree', 'email': 're@x.org',
        'roles': ['RE']}
NOBODY = {'_id': 'no1', 'name': 'No Body', 'email': 'no@x.org',
          'roles': ['AU']}
MANUS = {
    'm1': {'title': 'By Au', 'authors': [{'name': 'Au Thor',
                                         'email': 'AU@x.org'}],
           'referees': {'re1': {}}, 'state': 'referee-review',
           'text': 'Hello <script>alert(1)</script> *there*'},
    'm2': {'title': 'Someone else', 'authors': [{'name': 'X',
                                                'email': 'x@x.org'}],
           'referees': {}, 'state': 'submitted', 'text': ''},
    'm3': {'title': 'Turned down', 'authors': [{'name': 'Y',
                                               'email': 'y@x.org'}],
           'referees': {}, 'state': 'rejected', 'text': '',
           'history': {'2026-01-01': {'new_state': 'submitted'},
                       '2026-01-02': {'new_state': 'referee-review'},
                       '2026-01-03': {'new_state': 'rejected'}}},
}
PEOPLE = {p['email']: p for p in (ED_P, AU_P, RE_P, NOBODY)}


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with patch('manuscripts.core.query.fetch_dict',
               return_value=MANUS), \
         patch('manuscripts.core.query.fetch_by_key',
               side_effect=MANUS.get), \
         patch('people.query.fetch_by_email', side_effect=PEOPLE.get):
        yield app.test_client()


def log_in(client, email):
    with patch('backendcore.users.login.login', return_value='key'):
        return client.post('/login', data={'email': email,
                                           'password': 'pw'})


def test_nav_offers_login_when_logged_out(client):
    page = client.get('/').text
    assert 'href="/login"' in page
    assert 'Log out' not in page


def test_manuscripts_need_login(client):
    resp = client.get('/manuscripts')
    assert resp.status_code == HTTPStatus.FOUND
    assert '/login' in resp.headers['Location']


def test_bad_password_refused(client):
    with patch('backendcore.users.login.login', return_value=None):
        resp = client.post('/login', data={'email': 'au@x.org',
                                           'password': 'bad'})
    assert resp.status_code == HTTPStatus.UNAUTHORIZED
    assert client.get('/manuscripts').status_code == HTTPStatus.FOUND


def test_editor_list(client):
    log_in(client, 'ed@x.org')
    page = client.get('/manuscripts').text
    assert 'By Au' in page and 'Someone else' in page
    assert 'Log out' in page


def row_cells(page, title):
    """The classes of the pipeline cells in the row for this title."""
    row = page.split(f'>{title}</a>')[1].split('</tr>')[0]
    return re.findall(r'<td class="([^"]*)"', row)


def test_editor_sees_how_far_each_paper_has_got(client):
    log_in(client, 'ed@x.org')
    page = client.get('/manuscripts').text
    heads = re.findall(r'<th scope="col"[^>]*>([^<]*)</th>', page)
    assert heads == ['Paper', 'Submitted', 'Referee review',
                     'Author revisions', 'Editor review', 'Copy editing',
                     'Author review', 'Formatting', 'Published']
    assert row_cells(page, 'Someone else') == ['current'] + ['ahead'] * 7
    assert row_cells(page, 'By Au') == ['done', 'current'] + ['ahead'] * 6
    assert row_cells(page, 'Turned down') \
        == ['done', 'current rejected'] + ['ahead'] * 6
    assert '>Rejected<' in page


def test_author_list(client):
    log_in(client, 'au@x.org')
    page = client.get('/manuscripts').text
    assert 'By Au' in page and 'Someone else' not in page


def test_referee_list(client):
    log_in(client, 're@x.org')
    page = client.get('/manuscripts').text
    assert 'Papers you are refereeing' in page
    assert 'By Au' in page and 'Someone else' not in page


def test_direct_link_to_others_manuscript_forbidden(client):
    log_in(client, 'au@x.org')
    assert client.get('/manuscripts/m2').status_code == HTTPStatus.FORBIDDEN
    assert client.get('/manuscripts/nope').status_code \
        == HTTPStatus.NOT_FOUND


def test_manuscript_text_is_sanitized(client):
    log_in(client, 'au@x.org')
    page = client.get('/manuscripts/m1').text
    assert '<em>there</em>' in page
    assert '<script>' not in page


def test_login_redirect_stays_on_site(client):
    with patch('backendcore.users.login.login', return_value='key'):
        resp = client.post('/login?next=https://evil.example/',
                           data={'email': 'au@x.org', 'password': 'pw'})
    assert resp.headers['Location'] == '/manuscripts'


def test_footnotes_survive_cleaning():
    html = mbr.safe_markdown('Text.[^1]\n\n[^1]: A note.')
    assert 'class="footnote"' in html
    assert 'href="#fn:1"' in html


def test_logout(client):
    log_in(client, 'au@x.org')
    client.post('/logout')
    assert client.get('/manuscripts').status_code == HTTPStatus.FOUND
