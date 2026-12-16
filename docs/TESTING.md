# Testing — Image-AI-Cloud-Infra

## 1. Overview

Static checks only: a regression test for the Terraform supply-chain pins, formatting and validation. There is no `terraform test` suite and no automated plan against AWS.

## 2. Strategy and rules

- Every change passes the supply-chain test, `terraform fmt -check -recursive` and `terraform validate` before merging into `develop`.
- `tests/test_supply_chain.py` (Python standard library `unittest`, no dependencies) guards the Terraform supply-chain freeze ([AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze)). It fails when:
  - `terraform_SHA256SUMS` does not list exactly one Terraform version with a linux `amd64` and an `arm64` line;
  - the `Dockerfile` `ARG TERRAFORM_VERSION` or the root `required_version` (`= x.y.z`) differs from that version;
  - the `Dockerfile` installs Terraform from `apt.releases.hashicorp.com` or without `COPY terraform_SHA256SUMS` and `sha256sum -c`;
  - a workflow uses `hashicorp/setup-terraform`, runs `terraform init` without `-lockfile=readonly` or with `-upgrade`, or runs `init` without verifying Terraform against `terraform_SHA256SUMS`;
  - a provider in `required_providers` is not pinned exactly, or the set of providers and their versions differ from `.terraform.lock.hcl`;
  - `.terraform.lock.hcl` is missing, ignored by `.gitignore` or not tracked by git;
  - Dependabot updates the `terraform` ecosystem.
- Change the pins only as described in [SECURITY.md §5.5](SECURITY.md#55-closing-criterion); the test is updated in the same change, never to make a drift pass.
- Changes to the user data are tested by applying them in the `dev` workspace and checking the smoke test in [DEPLOYMENT.md](DEPLOYMENT.md#5-smoke-test).
- A `fix` commit ships with a regression test (enforced by `pr_checks.py`); add `terraform test` with the first fix that needs it.

## 3. Planned

- `terraform test` for the modules.
- `shellcheck` for `tf_templates/userdata.sh`.

## 4. How to run

### 4.1 Supply-chain test

From the repository root, with Python 3 (standard library only; this is what CI runs):

```bash
python3 -m unittest discover -s tests -v
```

Without a local Python, in a container. The image has no git, so the "tracked by git" part of `test_lock_file_is_committed` is skipped there:

```bash
docker run --rm -v "$PWD":/w:ro -w /w python:3.12-slim python -m unittest discover -s tests -v
```

### 4.2 Format, init and validate

From the repository root, with the tooling image built from this repository ([COMMANDS §3.1](COMMANDS.md#31-build-the-tooling-image)); no AWS credentials needed. During the Terraform supply-chain freeze do not use a `hashicorp/terraform` image: its Terraform is not checked against `terraform_SHA256SUMS`.

```bash
docker run --rm -v "$PWD":/w:ro -w /w terraform-1 terraform fmt -check -recursive
```

`init` writes `.terraform/`, so run it and `validate` on a copy of the tracked files or inside the tooling container ([COMMANDS §4](COMMANDS.md#4-tests-and-qa)). ⚠️ Supply-chain freeze ([AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze)): `init` always with `-lockfile=readonly` and never with `-upgrade`; it fails instead of changing the committed `.terraform.lock.hcl`.

```bash
terraform init -backend=false -input=false -lockfile=readonly
terraform validate
```

## 5. End-to-end tests on staging

N/A — no automated environment tests; use the smoke test of [DEPLOYMENT.md](DEPLOYMENT.md#5-smoke-test).

## 6. CI

| Workflow | When | What |
|----------|------|------|
| `CI` (`.github/workflows/ci.yml`) | PRs into `main`/`develop`, pushes to `develop` | `tests/test_supply_chain.py`; installs the Terraform version of `terraform_SHA256SUMS` after `sha256sum -c`; `terraform fmt -check -recursive`, `init -backend=false -lockfile=readonly`, `validate` |
| `PR checks` (`.github/workflows/pr-checks.yml`) | PRs into `main`/`develop` | `pr_checks.py` and gitleaks |

## 7. Test data

None.
