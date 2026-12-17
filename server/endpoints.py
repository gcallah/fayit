"""
The Fayit Insights API server.

All journal logic lives in the journal package (the `journal/` submodule);
this app just mounts its namespace alongside the BackEndCore namespaces it
relies on. `journal/` itself must be on PYTHONPATH, because the package
imports its modules by their top-level names (journal_api, manuscripts...).

The public web pages (server/site.py) are served at the root; the API's
Swagger docs are at /api/.
"""
from flask import Flask
from flask_cors import CORS
from flask_restx import Api

from journal_api.journal import api as journal

from backendcore.api.user_data import api as user_data
from backendcore.api.text import api as text
from backendcore.api.sec_manager import api as sec_manager

from server.site import site, JOURNAL_NAME

API_DOCS = '/api/'

app = Flask(__name__)
app.config['RESTX_ERROR_404_HELP'] = False
app.config['JSON_SORT_KEYS'] = False
CORS(app)
# The public pages go in first, so they own '/' (flask-restx also
# claims it when its docs live elsewhere).
app.register_blueprint(site)

api = Api(
    app,
    title=f'{JOURNAL_NAME} API Server',
    version='1.0',
    description='Manuscript, people and page management for '
                f'{JOURNAL_NAME}.',
    contact='Gene Callahan',
    contact_url='https://gcallah.github.io/',
    doc=API_DOCS,
)
for ns in (journal, user_data, text, sec_manager):
    api.add_namespace(ns)
