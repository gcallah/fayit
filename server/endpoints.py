"""
The combined app (web pages at '/', Swagger UI at /api/), for hosting
Fayit Insights on a single domain such as fayit.pythonanywhere.com.
See server/apps.py.
"""
from server.apps import create_app
from server.site import JOURNAL_NAME  # noqa: F401

app = create_app()
