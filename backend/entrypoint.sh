#!/bin/sh
set -e

if [ "${DJANGO_MIGRATE_ON_START:-false}" = "true" ]; then
  python manage.py migrate --noinput
fi

exec "$@"
