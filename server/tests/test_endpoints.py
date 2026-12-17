"""
Smoke tests: the app boots with the journal API mounted and can reach
its database.
"""
from http import HTTPStatus

import pytest

from server.endpoints import app, JOURNAL_NAME


@pytest.fixture
def client():
    app.config['TESTING'] = True
    return app.test_client()


def test_swagger_lists_journal(client):
    resp = client.get('/swagger.json')
    assert resp.status_code == HTTPStatus.OK
    spec = resp.get_json()
    assert JOURNAL_NAME in spec['info']['title']
    assert '/Journal/text/read' in spec['paths']
    assert '/Journal/manuscripts/read' in spec['paths']


def test_text_read(client):
    resp = client.get('/Journal/text/read')
    assert resp.status_code == HTTPStatus.OK
    assert isinstance(resp.get_json(), dict)


def test_masthead_read(client):
    resp = client.get('/Journal/people/masthead')
    assert resp.status_code == HTTPStatus.OK
