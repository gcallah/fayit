"""
The API-only and web-only apps serve what they should, and only that.
"""
from http import HTTPStatus

from server.api_app import app as api_app
from server.web_app import app as web_app


def test_api_app_swagger_at_root():
    client = api_app.test_client()
    resp = client.get('/')
    assert resp.status_code == HTTPStatus.OK
    assert 'swagger' in resp.text.lower()
    assert client.get('/Journal/text/read').status_code == HTTPStatus.OK


def test_api_app_has_no_pages():
    assert api_app.test_client().get('/about').status_code \
        == HTTPStatus.NOT_FOUND


def test_web_app_serves_pages():
    client = web_app.test_client()
    for path in ('/', '/about', '/masthead', '/submissions'):
        assert client.get(path).status_code == HTTPStatus.OK


def test_web_app_has_no_api():
    client = web_app.test_client()
    assert client.get('/swagger.json').status_code == HTTPStatus.NOT_FOUND
    assert client.get('/Journal/text/read').status_code \
        == HTTPStatus.NOT_FOUND
