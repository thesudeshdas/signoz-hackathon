#!/bin/sh
set -eu

uv run python manage.py migrate --noinput
uv run python manage.py seed_demo

exec "$@"
