# Contributing to ARC

## Local setup

Follow the Docker or direct development steps in the [README](README.md). Copy `.env.example` to `.env` for Compose and keep real credentials out of source control.

## Before submitting changes

- Run backend tests with `cd backend; py -3.12 -m pytest -q`.
- Run backend lint with `cd backend; py -3.12 -m ruff check app tests`.
- Run frontend checks with `cd frontend; npm run lint; npm run typecheck; npm run build`.
- Update the docs when a feature is added, changed, or still unavailable.
- Keep tenant-scoped reads and writes tied to the authenticated workspace.
- Label development retrieval clearly; do not present it as provider-generated output.

## Scope

ARC is currently an early development MVP. Keep pull requests focused and include evidence for tested workflows. Do not add decorative controls that do not work or claim metrics and model behavior that have not been verified.
