# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.1.1] - 2026-11-29

### Added

- Project rules and documentation: `AGENTS.md`, `CLAUDE.md` and `docs/` (architecture, commands, configuration, decisions, deployment, security, status, testing, troubleshooting).
- PR template, `pr-checks` workflow (branch flow, commit format, docs, secret files, gitleaks), CI workflow (`terraform fmt -check`, `init -backend=false`, `validate`) and a grouped weekly Dependabot configuration.

### Changed

- Terraform files formatted with `terraform fmt` (whitespace only).
- README restructured; license copyright holder set to `crmobeto97`.

### Security

- `.gitignore` now covers `.env`, `.env.*`, keys (`*.pem`, `*.key`) besides Terraform variable and state files.

## [1.1.0] - 2026-11-28

### Fixed

- The user data cloned a front-end repository name that does not exist, so the UI was never deployed; it now clones `Image-AI-UI`.

### Changed

- The user data passes `NODE_VERSION` (UI `.nvmrc`) and `PYTHON_VERSION` (backend `.python-version`) to `docker build`.

## [1.0.0] - 2026-11-28

### Added

- First versioned release: VPC and compute Terraform modules, ARM EC2 instances, security group for the backend and UI ports, EC2 user data that deploys both applications.
