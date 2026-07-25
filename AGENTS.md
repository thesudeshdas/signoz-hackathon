# AGENTS.md

## Repository purpose

This repository is the shared monorepo for the Agents of SigNoz hackathon. The
product direction is an AI reliability platform that turns SigNoz telemetry into
evidence-backed, documented, review-ready pull requests for lean engineering
teams.

Read these files before making architectural or product changes:

- `README.md`
- `docs/hackathon-brief.md`
- `docs/product-concept.md`
- relevant records under `docs/decisions/`

The product concept is the current source of truth. When implementation and
documentation disagree, call out the mismatch and update the appropriate
documentation as part of the change.

## Repository shape

- `projects/` contains self-contained applications and services.
- `infra/` contains shared SigNoz, OpenTelemetry Collector, Docker, and
  deployment configuration.
- `docs/ideas/` contains product ideas that are not yet decisions.
- `docs/decisions/` contains decisions that affect multiple projects or shared
  infrastructure.
- `assets/` contains diagrams, screenshots, branding, and demo media.
- `submissions/` contains the final pitch, demo script, links, and submission
  checklist.

Do not create nested Git repositories.

## Current implementation focus

The current branch is for the Django demo application described in
`docs/product-concept.md`. Unless a later decision changes the name, place it in
`projects/django-demo/` and keep it self-contained.

The demo application exists to prove this flow:

1. Trigger a deterministic, production-like issue.
2. Export useful traces, logs, and metrics through OpenTelemetry to SigNoz.
3. Preserve enough execution context to investigate the failure.
4. Allow an agent to correlate telemetry with the responsible code.
5. Produce a tested, documented fix through a pull request.

Do not build the product dashboard or agent-orchestration platform inside the
Django demo merely for convenience. Those are separate project boundaries.

## Django project conventions

- Keep settings environment-driven and commit an `.env.example`, never secrets.
- Use a supported Python version and pin dependencies in the chosen dependency
  manager's lock file.
- Keep development setup reproducible with a small documented command surface.
- Add migrations for model changes and commit them with the corresponding code.
- Keep business logic out of views when a service or domain module makes the
  behavior easier to test and investigate.
- Prefer structured logs with stable field names over prose-only logging.
- Propagate trace context across relevant request, task, and outbound-call
  boundaries.
- Add health/readiness endpoints only when they reflect real dependencies and
  useful operational state.
- Document local setup, environment variables, SigNoz connection steps, issue
  triggers, test commands, and the demo flow in `projects/django-demo/README.md`.

## Intentional issue rules

The demo will contain deliberate faults, but they must be controlled fixtures,
not accidental weaknesses.

- Every issue must be deterministic, reproducible, and safe to run locally.
- Give each scenario a stable identifier and document its trigger, expected
  telemetry, symptoms, root cause, and intended repair.
- Keep issue triggers isolated from ordinary happy-path behavior.
- Do not introduce real credential exposure, arbitrary code execution, unsafe
  deserialization, destructive data loss, or externally exploitable backdoors.
- Prefer realistic application failures such as query inefficiency, timeout
  handling, validation bugs, failed downstream calls, race conditions, and
  unhandled edge cases.
- Tests may encode the broken behavior for a scenario branch, but documentation
  must make that intent explicit so a deliberate failure is not mistaken for an
  unnoticed regression.

## SigNoz and observability rules

SigNoz is evidence for the workflow, not a decorative integration.

- Instrument meaningful request and application boundaries.
- Avoid high-cardinality attributes and never put secrets or sensitive user
  data in telemetry.
- Make service name, deployment environment, scenario identifier, and relevant
  error context easy to correlate across signals.
- Prefer standard OpenTelemetry instrumentation before custom spans; add custom
  spans or metrics only when they improve the investigation story.
- Keep collector and shared observability configuration in `infra/` when it is
  used by more than one project.

## Working practices

- Keep changes scoped to the requested project and preserve the monorepo
  boundaries.
- Check the worktree before editing and do not overwrite unrelated user work.
- Record cross-project architectural decisions under `docs/decisions/` with
  context, decision, alternatives, and consequences.
- Update nearby documentation when setup, environment variables, architecture,
  issue scenarios, or the demo flow changes.
- Add focused tests for new behavior and run the narrowest relevant checks
  during development, followed by the documented project validation suite.
- Do not claim a check passed unless it was run successfully.
- Do not deploy, push, open pull requests, rotate credentials, or send
  notifications unless the user explicitly asks.

## Definition of done

A change is complete when its behavior is implemented, relevant tests pass,
telemetry remains useful and safe, migrations and configuration examples are
included when needed, and the affected README or decision record accurately
describes how to run and demonstrate it.
