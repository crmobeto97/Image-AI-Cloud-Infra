# Decisions — Image-AI-Cloud-Infra

Dated log of technical and process decisions. Newest first.

## 2026-11-28 — Self-contained AGENTS.md

- **Decision**: `AGENTS.md` holds every working rule (git flow, commits, documentation, public repository rules) and is the only place where they are defined.

## 2026-11-28 — CI without AWS credentials

- **Decision**: CI runs `terraform fmt -check`, `init -backend=false` and `validate` only; `plan` and `apply` stay manual.
- **Reason**: no AWS credentials in a public repository's CI.

## 2026-11-28 — Dependabot for Terraform providers and actions only

- **Decision**: Dependabot tracks `terraform` and `github-actions` in one weekly grouped PR into `develop`; the tooling `Dockerfile` is not tracked.

## 2026-11-28 — Runtime versions read from the application repositories

- **Decision**: the user data passes `NODE_VERSION` from the UI's `.nvmrc` and `PYTHON_VERSION` from the backend's `.python-version` to `docker build`; this repository does not duplicate them.
- **Consequences**: release this repository before (or with) application releases that change their Dockerfiles.
