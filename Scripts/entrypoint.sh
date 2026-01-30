#!/bin/bash
set -e

# Create staticfiles directory if it doesn't exist and ensure permissions
mkdir -p /api/staticfiles
chmod -R 755 /api/staticfiles

# Run migrations and collect static files (non-interactive)
#python manage.py migrate --noinput
python manage.py collectstatic --noinput --clear

# If an explicit command was provided, run it; otherwise start gunicorn
if [ "$1" != "" ]; then
  exec "$@"
else
  exec /Scripts/gunicorn_start.sh
fi
