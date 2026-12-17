#!/usr/bin/env bash
# Run the Fayit Insights API locally, with its Swagger UI at
# http://127.0.0.1:8000/ (PORT=... to change).
exec "$(dirname "$0")/bin/dev_server.sh" server.api_app 8000 "API (Swagger UI)"
