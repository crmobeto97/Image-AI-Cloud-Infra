# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.2.0] - 2026-12-15

### Security

- Terraform supply-chain freeze after the HashiCorp CI incident of 2026-12-05 ([HCSEC-2026-64](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844); [SECURITY.md §5](SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64)): Terraform pinned to `= 1.17.2` and the AWS provider to `= 6.74.0`, both published before the incident.
- `.terraform.lock.hcl` is committed (no longer ignored), with its AWS provider hashes checked against HashiCorp's official SHA256SUMS for 6.74.0, published before the incident; CI runs `terraform init -lockfile=readonly`.
- The tooling image and CI install Terraform from the official zip verified with `sha256sum -c` against the committed `terraform_SHA256SUMS`, instead of the HashiCorp apt repository (image) and the latest release through `hashicorp/setup-terraform` (CI).
- Dependabot no longer updates the `terraform` ecosystem; `actions/checkout` is pinned to v7.0.1 by commit SHA in every workflow.
- New rule [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze): the commands that need the owner's approval until HashiCorp's all-clear.

### Added

- `tests/test_supply_chain.py`, run in CI: fails when the Terraform, provider, lock, workflow or Dependabot pins drift.

### Changed

- Docs: every `terraform init` uses `-lockfile=readonly`; TESTING checks formatting with the tooling image instead of `hashicorp/terraform:latest`.
- `.gitignore` ignores Python bytecode (`__pycache__/`, `*.pyc`).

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
