# Django Demo Architecture

## Purpose

The Django demo is a deliberately observable full-stack application used to
prove the hackathon workflow. A user interacts with a server-rendered frontend,
Django performs backend work, an intentional scenario produces a realistic
failure or degradation, and OpenTelemetry sends the resulting evidence to
SigNoz.

The demo application is not the agent runtime. It is the connected workload the
agent observes and repairs.

## System boundary

```mermaid
flowchart LR
    U[Demo user] -->|browser request| D[Django demo]
    D -->|traces, logs, metrics| O[OpenTelemetry Collector or SigNoz OTLP]
    O --> S[SigNoz]
    S <-->|SigNoz MCP| A[Investigation and remediation agent]
    A -->|read code, create branch, test fix| G[Git repository]
    A -->|open documented change| P[Pull request]
    P --> H[Human reviewer]
```

The two integrations are intentionally separate:

1. **Application telemetry:** Django exports OpenTelemetry signals using OTLP.
2. **Agent access:** the agent uses the SigNoz MCP server to query observability
   data and uses repository tooling to inspect and change code.

No MCP credential or coding-agent credential should be stored in the Django
application.

## Initial application shape

The first scaffold lives at `projects/django-demo/` and uses:

- Django 6.0 on Python 3.13
- server-rendered Django templates for the frontend
- Django views and services for backend behavior
- SQLite for the first local scaffold
- `uv` for dependency locking and reproducible commands
- explicit OpenTelemetry packages, configured entirely through environment
  variables

Server-rendered pages keep the first end-to-end demo in one deployable process
while still producing browser-to-view-to-database request paths. A separate SPA
can be introduced later if it materially improves the demo story.

## Planned project modules

- `config/`: settings, root URL configuration, and WSGI/ASGI entry points
- `demo/`: landing page and scenario catalog
- later domain apps: a small catalog/order workflow that can host realistic
  failure scenarios without turning the project into a large product build

## Telemetry conventions

Every scenario should be correlatable through stable, low-cardinality fields:

- `service.name=signoz-hackathon-django-demo`
- `deployment.environment.name`
- `service.version` set from the build or Git SHA
- `demo.scenario.id`, such as `DJ-001`
- `demo.run.id`, generated once per demonstration run

Secrets, raw authentication tokens, request bodies, email addresses, and other
sensitive user data must not be attached to telemetry.

For local development, the application may run normally without an exporter.
The observable command runs Django through `opentelemetry-instrument` with
auto-reload disabled so the instrumentation process is not duplicated.

## Reproducibility and reset model

Reset has three different meanings and should not be represented by one unsafe
web endpoint:

### Application-state reset

A future `reset_demo` Django management command will restore seed data and
scenario flags. If exposed through the UI, it must require a local/demo-only
reset key and must never execute shell or Git commands.

### Scenario reset

Each scenario should be independently enabled, triggered, and disabled. A run
identifier lets the team distinguish repeated demonstrations in SigNoz.

### Source-code reset

The orchestration layer—not Django—will restore the connected repository to a
known baseline Git reference before a new agent run. The safe model is an
isolated worktree or disposable clone created from a tagged baseline. The agent
creates a new branch and pull request for each run. The Django process must not
receive permission to rewrite its own repository.

## Delivery boundary

The hackathon's first complete workflow ends at a tested, documented pull
request. Deployment can be demonstrated later as an explicitly approved stage,
but it must not be silently coupled to error detection. Human review remains the
default gate.

## Implemented application

Pulse Market now provides a real catalog, session cart, transactional checkout,
inventory updates, session-scoped order history, admin integration, operator
scenario controls, deterministic seed/reset commands, request correlation IDs,
and four controlled scenarios.

It does not include SigNoz credentials, MCP configuration, the investigation
agent, repository reset automation, pull-request creation, or deployment
automation. Those remain separate system boundaries.

## References

- [SigNoz Python OpenTelemetry instrumentation](https://signoz.io/docs/instrumentation/opentelemetry-python/)
- [SigNoz MCP server](https://signoz.io/docs/ai/signoz-mcp-server/)
- [OpenTelemetry Python documentation](https://opentelemetry.io/docs/languages/python/)
- [Django 6.0 release notes](https://docs.djangoproject.com/en/6.0/releases/6.0/)
