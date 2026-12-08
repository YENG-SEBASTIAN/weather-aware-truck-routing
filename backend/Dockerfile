FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app
RUN useradd --create-home --uid 1000 app
EXPOSE 8000
ENTRYPOINT ["sh", "/app/entrypoint.sh"]


FROM base AS development

COPY requirements/ requirements/
RUN pip install -r requirements/development.txt
COPY --chown=app:app . .
USER app

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]


FROM base AS production

COPY requirements/ requirements/
RUN pip install -r requirements/production.txt
COPY --chown=app:app . .
# Placeholder values: collectstatic only needs importable settings.
RUN DJANGO_SECRET_KEY=collectstatic-only DATABASE_URL=postgres://build:build@localhost/build \
    python manage.py collectstatic --noinput
USER app

CMD ["sh", "-c", "exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${GUNICORN_WORKERS:-3} --timeout ${GUNICORN_TIMEOUT:-60} --access-logfile -"]
