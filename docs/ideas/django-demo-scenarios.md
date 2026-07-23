# Django Demo Scenario Catalog

## Goal

Choose a small set of failures that are easy to trigger, produce useful SigNoz
evidence, lead an agent to a specific code location, and have a safe,
demonstrable repair.

This began as an ideation catalog. The recommended first four scenarios are now
implemented in Pulse Market; the remaining candidates are uncommitted options.

## Selection criteria

A strong demo scenario is:

- deterministic and repeatable
- realistic for a lean Django team
- visible in more than one telemetry signal where useful
- diagnosable from telemetry plus repository context
- repairable with a focused code change and automated test
- safe to trigger without secrets, destructive data loss, or external abuse
- resettable without rewriting source code from inside the application

## Recommended first set

Implementation status: selected and available through `/demo/`.

| ID | Scenario | Trigger | Expected evidence | Likely repair |
| --- | --- | --- | --- | --- |
| `DJ-001` | Unhandled checkout edge case | Submit an order containing a seeded product with missing price data | HTTP 500 trace, exception log, failing view/service span | Validate the domain input and return a useful error state |
| `DJ-002` | N+1 catalog query | Open a seeded catalog containing many products and categories | Slow request trace with repeated SQL spans and elevated latency | Add `select_related` or `prefetch_related` and a query-count test |
| `DJ-003` | Downstream payment timeout | Run checkout against a local stub configured to exceed the client timeout | Long outbound span, timeout exception, failed checkout trace | Add bounded timeouts, exception mapping, and a retry/fallback policy |
| `DJ-004` | Duplicate order submission | Double-submit the same checkout request or replay an idempotency key | Two correlated requests, integrity error or duplicate records, business counter anomaly | Add an idempotency constraint and transactional handling |

Together these cover exceptions, database performance, distributed tracing,
dependency failure, and data-integrity behavior.

## Additional candidates

### Backend correctness

- `DJ-005`: invalid enum or status transition causes an uncaught exception
- `DJ-006`: missing related object produces a `DoesNotExist` failure
- `DJ-007`: timezone boundary applies a promotion incorrectly
- `DJ-008`: decimal and float mixing produces an incorrect total
- `DJ-009`: permission check exposes another seeded user's order

`DJ-009` is suitable only with synthetic data and must not become an actual
publicly exploitable authorization weakness.

### Database and performance

- `DJ-010`: missing database index makes an order-history filter slow
- `DJ-011`: overly broad query loads an unnecessarily large result set
- `DJ-012`: transaction ordering causes a reproducible inventory race
- `DJ-013`: connection exhaustion is simulated through a bounded local fixture

### Dependency and asynchronous work

- `DJ-014`: malformed response from a local shipping-price stub
- `DJ-015`: background notification task fails after the request succeeds
- `DJ-016`: retry policy amplifies a downstream failure into a retry storm
- `DJ-017`: trace context is lost between a request and a background task

Background-task scenarios require adding a queue such as Celery and should wait
until the synchronous request path works end to end.

### Frontend-to-backend flow

- `DJ-018`: stale form data fails optimistic concurrency validation
- `DJ-019`: frontend JavaScript expects JSON while the backend returns HTML for
  an error
- `DJ-020`: upload-size validation happens too late and produces a server error
- `DJ-021`: template rendering fails when optional context is absent

### Operational behavior

- `DJ-022`: health check reports healthy while a required dependency is down
- `DJ-023`: configuration error appears only on a specific endpoint
- `DJ-024`: a release-specific regression is correlated through
  `service.version`
- `DJ-025`: noisy logs obscure the actual exception until structured fields are
  introduced

## Suggested demonstration sequence

Start with `DJ-001` because it gives the clearest complete story: a user action,
an HTTP error, an exception trace, a precise code location, a small tested fix,
and a reviewable pull request.

Add `DJ-002` next to demonstrate that the platform handles performance problems,
not only crashes. Then add `DJ-003` to prove cross-service trace investigation.
Use `DJ-004` if time permits to demonstrate correctness and concurrency.

## Scenario contract

Before implementing a scenario, document:

1. Stable scenario ID and title
2. Seed data and prerequisites
3. Exact trigger steps
4. Expected user-visible symptom
5. Expected trace, log, and metric evidence
6. Root cause and responsible source file
7. Expected fix shape
8. Regression test
9. Application-state reset procedure
10. Baseline Git reference used for the agent run
