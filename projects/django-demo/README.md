# Pulse Market Django Demo

Pulse Market is a working full-stack commerce application built as the observed
workload for the Agents of SigNoz hackathon. Customers can browse seeded
products, maintain a session cart, complete a transactional checkout, and review
their orders. Demo operators can arm deterministic failure scenarios and reset
the application to a known state.

## Stack

- Python 3.13 and Django 6.0
- server-rendered Django templates and progressive form actions
- SQLite for the reproducible local demo
- `uv` with a committed dependency lock
- OpenTelemetry auto-instrumentation and OTLP export

## Local setup

```bash
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The database-aware health endpoint is available
at <http://127.0.0.1:8000/health/>.

The default local settings are for development only. Export values from
`.env.example` through your shell or preferred uncommitted environment loader
when you need overrides; Django intentionally does not auto-load `.env` files.

## Application flows

- `/`: product catalog and session-backed cart drawer
- `/checkout/`: validated checkout and local payment boundary
- `/orders/`: orders created in the current browser session
- `/demo/`: scenario controls and data reset
- `/admin/`: Django administration
- `/health/`: JSON health response that verifies database access

Checkout uses a database transaction, locks selected products, validates stock,
creates the order and order lines, and decrements inventory. Orders are protected
from casual cross-session access by a session allow-list; this demo does not yet
implement production authentication.

## Demo operator controls

The local operator key defaults to `local-demo-key`. Override it before any
shared deployment:

```bash
export DEMO_OPERATOR_KEY='replace-with-a-random-secret'
```

The scenario console can arm or disarm one failure at a time. To restore seed
products, stock, scenario state, carts, and orders through the UI, use the reset
control. The equivalent local command is:

```bash
uv run python manage.py reset_demo
```

The reset only changes application data. It never invokes Git or rewrites source
code.

## Run with SigNoz tracing

Export the OTLP variables from `.env.example` using your SigNoz region and local
ingestion key, then run:

```bash
uv run opentelemetry-instrument \
  python manage.py runserver 0.0.0.0:8000 --noreload
```

The `--noreload` flag avoids the extra process created by Django's development
reloader. Every response includes an `X-Demo-Run-ID`; callers can also provide a
valid UUID in that header to correlate a controlled run. Custom checkout and
payment spans add the same run ID and relevant scenario ID.

SigNoz MCP is configured in the investigation agent, not this application.
Pulse Market only exports OpenTelemetry signals.

## Validation

```bash
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test
uv run python -m compileall config demo
uv run ruff format --check config demo
uv run ruff check config demo
```

## Docker

```bash
docker build -t signoz-django-demo .
docker run --rm -p 8000:8000 --env-file .env signoz-django-demo
```

The container entrypoint applies migrations and seeds an empty database before
starting the instrumented server. Do not commit `.env` or SigNoz credentials.

## Documentation

- [`../../docs/django-demo-architecture.md`](../../docs/django-demo-architecture.md)
- [`../../docs/django-demo-runbook.md`](../../docs/django-demo-runbook.md)
- [`../../docs/ideas/django-demo-scenarios.md`](../../docs/ideas/django-demo-scenarios.md)
- [`../../docs/decisions/0001-django-demo-foundation.md`](../../docs/decisions/0001-django-demo-foundation.md)
