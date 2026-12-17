"""The public web pages alone (run by web.sh)."""
from server.apps import create_web_app

app = create_web_app()
