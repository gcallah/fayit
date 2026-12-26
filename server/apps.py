"""
The Flask apps that serve Fayit Insights.

- create_api_app(): just the API, with its Swagger UI at '/'  (local.sh)
- create_web_app(): just the public web pages                 (web.sh)
- create_app():     both, for hosting on one domain: pages at '/',
                    Swagger UI at /api/ (PythonAnywhere, via endpoints.py)

All journal logic lives in the journal package (the `journal/` submodule).
`journal/` itself must be on PYTHONPATH, because the package imports its
modules by their top-level names (journal_api, manuscripts...).
"""
from flask import Flask
from flask_cors import CORS
from flask_restx import Api
from werkzeug.middleware.proxy_fix import ProxyFix

from journal_api.journal import api as journal

from backendcore.api.user_data import api as user_data
from backendcore.api.text import api as text
from backendcore.api.sec_manager import api as sec_manager

from server import config
from server.members import members
from server.site import site, JOURNAL_NAME
from server.submit import submit, MAX_UPLOAD_MB

NAMESPACES = (journal, user_data, text, sec_manager)
SWAGGER_AT_ROOT = '/'
SWAGGER_BESIDE_SITE = '/api/'


def new_flask_app():
    app = Flask(__name__)
    app.config['RESTX_ERROR_404_HELP'] = False
    app.config['JSON_SORT_KEYS'] = False
    CORS(app)
    return app


def add_api(app, doc):
    api = Api(
        app,
        title=f'{JOURNAL_NAME} API Server',
        version='1.0',
        description='Manuscript, people and page management for '
                    f'{JOURNAL_NAME}.',
        contact='Gene Callahan',
        contact_url='https://gcallah.github.io/',
        doc=doc,
    )
    for ns in NAMESPACES:
        api.add_namespace(ns)
    return api


def create_api_app():
    app = new_flask_app()
    add_api(app, SWAGGER_AT_ROOT)
    return app


def add_site(app):
    app.secret_key = config.secret_key()
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    # PythonAnywhere serves us behind a proxy that says the request came
    # over https; trust it, so links we write out (e.g. in emails) match.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    app.register_blueprint(site)
    app.register_blueprint(members)
    app.register_blueprint(submit)
    app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_MB * 1024 * 1024


def create_web_app():
    app = new_flask_app()
    add_site(app)
    return app


def create_app():
    app = new_flask_app()
    # The pages go in first, so they own '/' (flask-restx also claims it
    # when its docs live elsewhere).
    add_site(app)
    add_api(app, SWAGGER_BESIDE_SITE)
    return app
