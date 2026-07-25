# SigNoz Hackathon 2026

Shared workspace for the [Agents of SigNoz hackathon](https://www.wemakedevs.org/hackathons/signoz), running July 20–26, 2026.

This repository is a monorepo: every experiment or product lives in its own folder under `projects/`, while research, ideation, shared infrastructure, assets, and submission material stay together.

## Repository layout

```text
.
├── assets/              # Images, diagrams, screenshots, and demo media
├── docs/
│   ├── decisions/       # Architecture and product decisions
│   └── ideas/           # Raw and developed project ideas
├── infra/               # Shared SigNoz, OpenTelemetry, and deployment setup
├── projects/            # Independent apps, services, and experiments
└── submissions/         # Final pitch, demo script, links, and submission copy
```

## Adding a project

Create one self-contained directory under `projects/`:

```text
projects/<project-name>/
├── README.md
├── src/
└── ...
```

Each project should document:

- problem and intended user
- chosen hackathon track
- how it uses SigNoz
- local setup and required environment variables
- demo flow and current status

Do not initialize nested Git repositories. If a project later needs its own repository, split it out deliberately while preserving history.

## Hackathon focus

Every submitted project must use or integrate with SigNoz. Judging emphasizes impact, creativity, technical excellence, use of SigNoz, user experience, and presentation quality.

## Product direction

Read the current [product concept](docs/product-concept.md): an AI reliability platform built on SigNoz that moves incidents from telemetry to investigated, documented, review-ready code fixes.

## Status

The first working project is [Pulse Market](projects/django-demo/), a full-stack
Django demo with reproducible commerce flows, OpenTelemetry dependencies,
operator-controlled failure scenarios, and deterministic data reset. The product
platform, SigNoz MCP agent, pull-request workflow, and deployment automation are
still in design.
