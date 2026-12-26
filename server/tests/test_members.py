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
def saved_settings():
    """Settings kept in a dict instead of the database."""
    store = {}

    def save(code, value, editor):
        store[code] = {'code': code, 'value': str(value), 'editor': editor}
    with patch('settings.query._stored', side_effect=lambda: dict(store)), \
         patch('settings.query._save', side_effect=save):
        yield store


@pytest.fixture
def client(saved_settings):
    app.config['TESTING'] = True
    with patch('manuscripts.core.query.fetch_dict',
               return_value=MANUS), \
         patch('manuscripts.core.query.fetch_by_key',
               side_effect=MANUS.get), \
         patch('people.query.fetch_by_email', side_effect=PEOPLE.get), \
         patch('manuscripts.core.workflow.actions_for', return_value=[]):
        yield app.test_client()


def log_in(client, email):
    with patch('backendcore.users.login.login', return_value='key'):
        return client.post('/login', data={'email': email,
                                           'password': 'pw'})


def test_nav_offers_login_when_logged_out(client):
    page = client.get('/').text
    assert 'href="/login"' in page
    assert 'Log out' not in page
    assert 'href="/manuscripts"' not in page
    assert 'href="/settings"' not in page


def test_nav_for_editor_has_settings(client):
    log_in(client, 'ed@x.org')
    page = client.get('/').text
    assert 'href="/manuscripts"' in page and 'href="/settings"' in page


def test_nav_for_author_has_no_settings(client):
    log_in(client, 'au@x.org')
    page = client.get('/').text
    assert 'href="/manuscripts"' in page
    assert 'href="/settings"' not in page


def test_settings_need_login(client):
    resp = client.get('/settings')
    assert resp.status_code == HTTPStatus.FOUND
    assert '/login' in resp.headers['Location']


def test_settings_only_for_editors(client):
    for email in ('au@x.org', 're@x.org'):
        log_in(client, email)
        assert client.get('/settings').status_code == HTTPStatus.FORBIDDEN
        assert client.post('/settings', data={
            'aging_green_days': '1', 'aging_yellow_days': '2',
        }).status_code == HTTPStatus.FORBIDDEN


def test_settings_show_defaults(client):
    log_in(client, 'ed@x.org')
    page = client.get('/settings').text
    assert 'value="30"' in page and 'value="60"' in page


def test_settings_saved(client, saved_settings):
    log_in(client, 'ed@x.org')
    resp = client.post('/settings', data={'aging_green_days': '7',
                                          'aging_yellow_days': '14'})
    assert resp.status_code == HTTPStatus.OK
    assert 'Saved.' in resp.text and 'value="7"' in resp.text
    assert saved_settings['aging_green_days']['editor'] == 'ed@x.org'
    assert 'under 7 days' in client.get('/manuscripts').text


def test_bad_settings_refused(client, saved_settings):
    log_in(client, 'ed@x.org')
    resp = client.post('/settings', data={'aging_green_days': '20',
                                          'aging_yellow_days': '10'})
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'later than the green' in resp.text
    assert saved_settings == {}


def test_dot_coloured_by_age(client):
    log_in(client, 'ed@x.org')
    page = client.get('/manuscripts').text
    # m3 is rejected, so doesn't age; m1 and m2 have no history, so
    # their age is unknown.
    assert 'class="dot red"' not in page
    with patch.dict(MANUS['m2'], history={
            '2020-01-01T00:00:00': {'new_state': 'submitted'}}):
        page = client.get('/manuscripts').text
    assert 'class="dot red"' in page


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
    heads = re.findall(r'<th scope="col"[^>]*>(.*?)</th>', page)
    assert heads == ['Paper', 'Submitted', 'Referee<br>review',
                     'Author<br>revisions', 'Editor<br>review',
                     'Copy<br>editing', 'Author<br>review', 'Formatting',
                     'Published']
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


@pytest.fixture
def added():
    """Record add_person calls instead of writing to the database."""
    calls = []

    def fake_add(name, email, roles, affiliation=''):
        import people.admin as padm
        name, email, roles = padm.check(name, email, roles)
        calls.append((name, email, roles, affiliation))
        return {'person': {'name': name, 'email': email},
                'created': True, 'added': roles}
    with patch('people.admin.add_person', side_effect=fake_add), \
         patch('people.query.fetch_dict', return_value={}), \
         patch('server.members.reload_site') as reload:
        yield calls, reload


def test_people_link_only_for_editors(client):
    assert 'href="/people"' not in client.get('/').text
    log_in(client, 'au@x.org')
    assert 'href="/people"' not in client.get('/').text
    log_in(client, 'ed@x.org')
    assert 'href="/people"' in client.get('/').text


def test_people_pages_only_for_editors(client, added):
    assert client.get('/people').status_code == HTTPStatus.FOUND
    assert client.get('/people/add').status_code == HTTPStatus.FOUND
    for email in ('au@x.org', 're@x.org'):
        log_in(client, email)
        assert client.get('/people').status_code == HTTPStatus.FORBIDDEN
        assert client.get('/people/add').status_code == HTTPStatus.FORBIDDEN
        assert client.post('/people/add', data={
            'name': 'X', 'email': 'x@y.org', 'roles': ['RE'],
        }).status_code == HTTPStatus.FORBIDDEN
    assert added[0] == []


def test_add_person(client, added):
    calls, reload = added
    log_in(client, 'ed@x.org')
    page = client.get('/people/add').text
    assert 'value="RE"' in page and 'Referee' in page
    resp = client.post('/people/add', data={
        'name': 'Ada Obi', 'email': 'ada@x.org', 'affiliation': 'Jos',
        'roles': ['RE', 'EB']})
    assert resp.status_code == HTTPStatus.OK
    assert 'Added Ada Obi' in resp.text
    assert calls == [('Ada Obi', 'ada@x.org', ['RE', 'EB'], 'Jos')]
    reload.assert_called_once()


def test_add_person_needs_a_role(client, added):
    calls, reload = added
    log_in(client, 'ed@x.org')
    resp = client.post('/people/add', data={'name': 'Ada Obi',
                                        'email': 'ada@x.org'})
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'at least one role' in resp.text
    assert 'value="Ada Obi"' in resp.text
    assert calls == [] and not reload.called


# Submitting a paper.
import io  # noqa: E402

SUBMISSION = {'title': 'A Paper', 'abstract': 'Short.',
              'author_name': ['Ada Obi', ''],
              'author_email': ['ada@x.org', ''],
              'text': 'The text.'}


@pytest.fixture
def submitted():
    with patch('manuscripts.core.submit.submit',
               return_value='m9') as submit:
        yield submit


def test_submit_form_is_public(client):
    page = client.get('/submit').text
    assert 'name="title"' in page and 'type="file"' in page
    assert page.count('name="author_name"') == 4


def test_submit_paper(client, submitted):
    resp = client.post('/submit', data=SUBMISSION)
    assert resp.status_code == HTTPStatus.OK
    assert 'We have received <strong>A Paper</strong>' in resp.text
    args, kwargs = submitted.call_args
    assert args == ('A Paper', 'Short.', [
        {'name': 'Ada Obi', 'email': 'ada@x.org'},
        {'name': '', 'email': ''}])
    assert kwargs['text'] == 'The text.'


def test_submit_with_file(client, submitted):
    data = dict(SUBMISSION, text='',
                file=(io.BytesIO(b'words'), 'paper.docx'))
    client.post('/submit', data=data, content_type='multipart/form-data')
    assert submitted.call_args.kwargs['file'].filename == 'paper.docx'


def test_refused_submission_keeps_what_was_typed(client):
    with patch('manuscripts.core.submit.submit',
               side_effect=ValueError('Please include an abstract.')):
        resp = client.post('/submit', data=SUBMISSION)
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'Please include an abstract.' in resp.text
    assert 'value="A Paper"' in resp.text and 'value="ada@x.org"' in resp.text


def test_robots_get_thanks_but_nothing_added(client, submitted):
    resp = client.post('/submit', data=dict(SUBMISSION,
                                            website='http://spam'))
    assert resp.status_code == HTTPStatus.OK
    submitted.assert_not_called()


def test_upload_too_large(client):
    big = io.BytesIO(b'x' * (21 * 1024 * 1024))
    resp = client.post('/submit', data=dict(SUBMISSION, file=(big, 'p.md')),
                       content_type='multipart/form-data')
    assert resp.status_code == HTTPStatus.REQUEST_ENTITY_TOO_LARGE
    assert 'limit is 20 MB' in resp.text


def test_submissions_page_links_to_form():
    import os
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'content',
                        'pages', 'submissions.md')
    with open(path) as f:
        page = f.read()
    assert 'href="/submit"' in page and 'gcallah@mac.com' not in page


# Editing page texts.
@pytest.fixture
def texts():
    store = {'submissions': {'title': 'submissions',
                             'text': '# Submission Guidelines\n\nOld.\n'},
             'home': {'title': 'home', 'text': 'Welcome.'}}

    def update(title, text, editor):
        store[title] = {'title': title, 'text': text, 'Editor': editor}
    with patch('text.query.fetch_by_key', side_effect=store.get), \
         patch('text.query.update', side_effect=update), \
         patch('server.members.reload_site') as reload:
        yield store, reload


def test_edit_link_only_for_editors(client, texts):
    assert 'Edit this page' not in client.get('/submissions').text
    log_in(client, 'au@x.org')
    assert 'Edit this page' not in client.get('/submissions').text
    log_in(client, 'ed@x.org')
    page = client.get('/submissions').text
    assert 'href="/edit/submissions"' in page


def test_only_editors_may_edit(client, texts):
    assert client.get('/edit/submissions').status_code == HTTPStatus.FOUND
    log_in(client, 'au@x.org')
    assert client.get('/edit/submissions').status_code \
        == HTTPStatus.FORBIDDEN
    assert client.post('/edit/submissions', data={'text': 'Hacked'}) \
        .status_code == HTTPStatus.FORBIDDEN
    assert 'Old.' in texts[0]['submissions']['text']


def test_edit_page(client, texts):
    store, reload = texts
    log_in(client, 'ed@x.org')
    assert 'Old.\n</textarea>' in client.get('/edit/submissions').text
    resp = client.post('/edit/submissions',
                       data={'text': '# Guidelines\n\nNew.'})
    assert resp.status_code == HTTPStatus.FOUND
    assert resp.headers['Location'] == '/submissions'
    assert store['submissions'] == {'title': 'submissions',
                                    'text': '# Guidelines\n\nNew.\n',
                                    'Editor': 'ed@x.org'}
    reload.assert_called_once()
    assert '<h1>Guidelines</h1>' in client.get('/submissions').text


def test_edit_home_page(client, texts):
    log_in(client, 'ed@x.org')
    assert 'href="/edit/"' in client.get('/').text
    resp = client.post('/edit/', data={'text': 'Hello.'})
    assert resp.headers['Location'] == '/'


def test_empty_page_refused(client, texts):
    log_in(client, 'ed@x.org')
    resp = client.post('/edit/submissions', data={'text': '  '})
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'cannot be empty' in resp.text
    assert 'Old.' in texts[0]['submissions']['text']


def test_unknown_page(client, texts):
    log_in(client, 'ed@x.org')
    assert client.get('/edit/nope').status_code == HTTPStatus.NOT_FOUND


def test_page_text_is_sanitized(client, texts):
    texts[0]['home']['text'] = 'Hi <script>alert(1)</script> ' \
        '<a class="button-link" href="/submit">Go</a>'
    page = client.get('/').text
    assert '<script>alert' not in page
    assert 'class="button-link" href="/submit"' in page


LISTED = {'a': {'_id': 'a', 'name': 'Zed Zulu', 'email': 'z@x.org',
                'roles': ['RE']},
          'b': {'_id': 'b', 'name': 'Ada Obi', 'email': 'a@x.org',
                'roles': ['DE', 'AU'], 'affiliation': 'Jos'}}


def test_people_list(client):
    log_in(client, 'ed@x.org')
    with patch('people.query.fetch_dict', return_value=LISTED):
        page = client.get('/people').text
        reffing = client.get('/people?role=RE').text
        assert client.get('/people?role=ZZ').status_code \
            == HTTPStatus.NOT_FOUND
    assert page.index('Ada Obi') < page.index('Zed Zulu')
    assert 'Deputy Editor, Author' in page and '>Jos<' in page
    assert 'Everyone (2)' in page and 'Referee (1)' in page
    assert 'role=ED' not in page        # no one holds it
    assert 'href="/people/add"' in page
    assert 'Zed Zulu' in reffing and 'Ada Obi' not in reffing


# Temporary passwords and the Account page.
@pytest.fixture
def logins():
    """Who has a login, without touching the user database."""
    have = {'ed@x.org'}
    with patch('people.accounts.has_login',
               side_effect=lambda e: e in have), \
         patch('people.accounts.issue',
               return_value='maple-river-stone-47') as issue:
        yield have, issue


def test_people_list_shows_login_buttons(client, logins):
    log_in(client, 'ed@x.org')
    with patch('people.query.fetch_dict', return_value={
            'a': ED_P, 'b': AU_P}):
        page = client.get('/people').text
    assert 'New password' in page and 'Create login' in page


def test_issue_password(client, logins):
    _, issue = logins
    log_in(client, 'ed@x.org')
    resp = client.post('/people/password', data={'email': 'AU@x.org '})
    assert resp.status_code == HTTPStatus.OK
    assert resp.headers['Cache-Control'] == 'no-store'
    assert 'maple-river-stone-47' in resp.text
    assert 'Login created for Au Thor' in resp.text
    issue.assert_called_once_with('au@x.org')
    link = re.search(r'href="(mailto:[^"]+)"', resp.text).group(1)
    assert link.startswith('mailto:au%40x.org?subject=Your%20Fayit')
    assert 'maple-river-stone-47' in link and 'Dear%20Au' in link


def test_only_editors_issue_passwords(client, logins):
    _, issue = logins
    log_in(client, 'au@x.org')
    assert client.post('/people/password', data={'email': 're@x.org'}) \
        .status_code == HTTPStatus.FORBIDDEN
    log_in(client, 'ed@x.org')
    assert client.post('/people/password', data={'email': 'zz@x.org'}) \
        .status_code == HTTPStatus.NOT_FOUND
    issue.assert_not_called()


def test_temporary_password_sends_you_to_account(client):
    with patch('people.accounts.must_change', return_value=True):
        resp = log_in(client, 'au@x.org')
        assert resp.headers['Location'] == '/account'
        page = client.get('/account').text
    assert 'temporary password' in page and 'Au Thor' in page


def test_account_needs_login(client):
    assert client.get('/account').status_code == HTTPStatus.FOUND


def test_change_password(client):
    log_in(client, 'au@x.org')
    assert 'href="/account"' in client.get('/').text
    with patch('people.accounts.change_password') as change, \
         patch('people.accounts.must_change', return_value=False):
        resp = client.post('/account', data={
            'current': 'old', 'new': 'new words here',
            'again': 'new words here'})
    assert 'has been changed' in resp.text
    change.assert_called_once_with('au@x.org', 'old', 'new words here',
                                   'new words here')


def test_bad_password_change(client):
    log_in(client, 'au@x.org')
    with patch('people.accounts.change_password',
               side_effect=ValueError("The new passwords don't match.")), \
         patch('people.accounts.must_change', return_value=False):
        resp = client.post('/account', data={'current': 'x', 'new': 'y',
                                             'again': 'z'})
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'match' in resp.text


def test_links_follow_forwarded_https(client, logins):
    log_in(client, 'ed@x.org')
    resp = client.post('/people/password', data={'email': 'au@x.org'},
                       headers={'X-Forwarded-Proto': 'https'})
    assert 'at https://localhost/login' in resp.text


# Moving papers through the editorial process.
ED_ACTIONS = [
    {'action': 'reject', 'label': 'Reject', 'needs': None,
     'to': 'rejected', 'confirm': True},
    {'action': 'assign-referee', 'label': 'Assign a new referee',
     'needs': 'new_referee', 'to': None, 'confirm': False},
]


@pytest.fixture
def workflow():
    with patch('manuscripts.core.workflow.actions_for',
               side_effect=lambda email, mid:
               ED_ACTIONS if email == 'ed@x.org' else []), \
         patch('manuscripts.core.workflow.referee_candidates',
               return_value=[('re1', 'Ref Eree')]), \
         patch('manuscripts.core.workflow.referees', return_value=[]), \
         patch('manuscripts.core.workflow.history', return_value=[]), \
         patch('manuscripts.core.workflow.perform',
               return_value='rejected') as perform:
        yield perform


def test_dot_links_to_actions_for_those_who_can_act(client, workflow):
    log_in(client, 'ed@x.org')
    assert 'href="/manuscripts/m2/actions"' in \
        client.get('/manuscripts').text
    log_in(client, 'au@x.org')
    assert '/actions"' not in client.get('/manuscripts').text


def test_actions_page(client, workflow):
    log_in(client, 'ed@x.org')
    page = client.get('/manuscripts/m2/actions').text
    assert 'value="reject"' in page and 'Assign a new referee' in page
    assert '<option value="re1">Ref Eree</option>' in page
    assert 'name="shown_state" value="submitted"' in page
    assert 'class="danger"' in page        # reject asks for confirmation


def test_take_action(client, workflow):
    log_in(client, 'ed@x.org')
    resp = client.post('/manuscripts/m2/actions', data={
        'action': 'reject', 'shown_state': 'submitted'})
    assert resp.status_code == HTTPStatus.FOUND
    assert resp.headers['Location'] == '/manuscripts'
    workflow.assert_called_once_with(
        'ed@x.org', 'm2', 'reject', 'submitted', referee=None, state=None,
        verdict=None, report=None)
    assert 'class="flash"' in client.get('/manuscripts').text


def test_refused_action_explained(client, workflow):
    workflow.side_effect = ValueError('This paper has moved on.')
    log_in(client, 'ed@x.org')
    resp = client.post('/manuscripts/m2/actions', data={
        'action': 'reject', 'shown_state': 'submitted'})
    assert resp.status_code == HTTPStatus.BAD_REQUEST
    assert 'moved on' in resp.text


def test_actions_page_needs_sight_of_paper(client, workflow):
    log_in(client, 'au@x.org')
    assert client.get('/manuscripts/m2/actions').status_code \
        == HTTPStatus.FORBIDDEN
    assert client.post('/manuscripts/m2/actions', data={
        'action': 'reject', 'shown_state': 'submitted'}).status_code \
        == HTTPStatus.FORBIDDEN
    workflow.assert_not_called()
    assert client.get('/manuscripts/zz/actions').status_code \
        == HTTPStatus.NOT_FOUND
