# Pulse Market Demo Runbook

## Purpose

This runbook covers the reproducible Django portion of the incident-remediation
demo. It does not configure SigNoz MCP, start the future agent runtime, reset Git,
open a pull request, or deploy a fix.

## Start from a clean application state

From `projects/django-demo/`:

```bash
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py reset_demo
uv run python manage.py runserver
```

For an instrumented run, export the OTLP settings in `.env.example` and replace
the last command with:

```bash
uv run opentelemetry-instrument \
  python manage.py runserver 0.0.0.0:8000 --noreload
```

## Healthy flow

1. Open `/` and add one or more in-stock products.
2. Open the cart and continue to checkout.
3. Submit the seeded email and delivery name.
4. Confirm that the order detail page appears.
5. Open `/orders/` and verify that the order belongs to the current session.
6. Confirm that the product stock decreased.

Every response includes `X-Demo-Run-ID`. For repeatable correlation, send a UUID
in the request header with the same name.

## Operator access

Open `/demo/`. Local controls use `local-demo-key` unless
`DEMO_OPERATOR_KEY` is overridden. Each state-changing control is a CSRF-protected
POST and requires the key.

Never use the local default key on a shared or public instance.

## Scenario DJ-001: checkout edge case

1. Reset demo data.
2. Arm `DJ-001` in `/demo/`.
3. Add **Orbit Flask** to the cart.
4. Submit checkout.

Expected result: checkout raises a `TypeError` while calculating an intentionally
missing effective price. The order transaction does not write an order or change
stock. The trigger counter increments before the failure.

Expected evidence: HTTP 500 trace, exception event, checkout span, scenario ID,
run ID, and the responsible service line.

## Scenario DJ-002: N+1 catalog query

1. Reset demo data.
2. Arm `DJ-002`.
3. Open `/`.

Expected result: the page still renders, but the optimized category join is
removed and template category access creates repeated queries.

Expected evidence: a successful but less efficient catalog trace containing
repeated category SQL spans.

## Scenario DJ-003: payment timeout

1. Reset demo data.
2. Arm `DJ-003`.
3. Add any product and submit checkout.

Expected result: the local payment boundary waits for
`DEMO_PAYMENT_DELAY_SECONDS` and raises `DemoPaymentTimeout`. No order or stock
change is committed.

Expected evidence: HTTP 500 trace, failed `demo.payment.authorize` span, scenario
ID, and run ID.

## Scenario DJ-004: duplicate order

1. Reset demo data.
2. Arm `DJ-004`.
3. Complete one checkout successfully.
4. Add another product and complete checkout again.

Expected result: both requests use the same deliberate idempotency key. The
second checkout raises a database uniqueness error while the first order remains
valid.

Expected evidence: a successful first trace followed by a failed checkout trace
with an integrity error.

## Reset after a run

Use the reset form in `/demo/` or run:

```bash
uv run python manage.py reset_demo
```

This deletes demo orders, restores product stock, recreates scenario records,
and disarms every scenario. UI reset also clears the current browser's cart and
order allow-list.

Source reset is intentionally not available through Django. The future agent
runner must use a disposable clone or isolated worktree based on a known Git
reference.
