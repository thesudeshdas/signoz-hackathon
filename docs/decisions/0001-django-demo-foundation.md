# 0001: Django Demo Foundation

Status: Accepted

## Context

The hackathon needs a controlled application that can emit realistic failures,
send their telemetry to SigNoz, and act as the repository an investigation agent
repairs. The first phase must remain small enough to understand and reset during
a live demonstration.

## Decision

- Create the application under `projects/django-demo/`.
- Use Django 6.0 with Python 3.13.
- Use server-rendered Django templates for the initial frontend and Django views
  and services for backend behavior.
- Use SQLite for the scaffold and early scenarios.
- Use `uv` and commit `uv.lock` for reproducible dependency installation.
- Keep telemetry configuration environment-driven and use OpenTelemetry's OTLP
  exporter rather than a SigNoz-specific SDK.
- Keep SigNoz MCP configuration in the future agent/orchestration boundary, not
  in Django.
- End the initial autonomous remediation flow at a pull request. Deployment is a
  separate, explicitly approved stage.
- Reset demo data through a Django management command and reset source code from
  an isolated Git worktree or disposable clone managed outside Django.

## Alternatives considered

### Separate JavaScript frontend

This would demonstrate an additional browser/service boundary, but it adds build,
deployment, CORS, and trace-propagation work before the core workflow is proven.
It can be introduced later if the presentation benefits justify the cost.

### PostgreSQL from the first commit

PostgreSQL is closer to production and will be useful for concurrency and query
scenarios. SQLite keeps the initial scaffold runnable with no external service.
The database should be revisited before implementing scenarios that depend on
production database behavior.

### A web endpoint that resets the Git repository

Rejected. Allowing the running Django application to execute Git reset commands
would expand its permissions and create an unsafe control surface. Repository
reset belongs to a dedicated demo runner or orchestration service.

## Consequences

- The initial demo is one process and can be run quickly by any contributor.
- Frontend and backend activity remains visible in a single Django request trace.
- Some distributed and production-database scenarios are intentionally deferred.
- Agent and MCP credentials remain isolated from the observed application.
- Later stack changes require a new decision record when they affect multiple
  parts of the demo.
