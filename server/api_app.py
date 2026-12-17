"""The API alone, Swagger UI at '/' (run by local.sh)."""
from server.apps import create_api_app

app = create_api_app()
