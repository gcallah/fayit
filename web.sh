#!/usr/bin/env bash
# Run the Fayit Insights web pages locally at http://127.0.0.1:8080/
# (PORT=... to change).
exec "$(dirname "$0")/bin/dev_server.sh" server.web_app 8080 "web site"
