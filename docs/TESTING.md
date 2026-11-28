# Testing — Image-AI-Cloud-Infra

## 1. Overview

Static checks only: formatting and validation. There is no `terraform test` suite and no automated plan against AWS.

## 2. Strategy and rules

- Every change passes `terraform fmt -check -recursive` and `terraform validate` before merging into `develop`.
- Changes to the user data are tested by applying them in the `dev` workspace and checking the smoke test in [DEPLOYMENT.md](DEPLOYMENT.md#5-smoke-test).
- A `fix` commit ships with a regression test (enforced by `pr_checks.py`); add `terraform test` with the first fix that needs it.

## 3. Planned

- `terraform test` for the modules.
- `shellcheck` for `tf_templates/userdata.sh`.

## 4. How to run

From the repository root, with the official image (no AWS credentials needed):

```bash
docker run --rm -v "$PWD":/w:ro -w /w hashicorp/terraform:latest fmt -check -recursive
```

`init` writes `.terraform/`, so run it and `validate` on a copy of the tracked files or inside the tooling container ([COMMANDS §4](COMMANDS.md#4-tests-and-qa)):

```bash
terraform init -backend=false -input=false
terraform validate
```

## 5. End-to-end tests on staging

N/A — no automated environment tests; use the smoke test of [DEPLOYMENT.md](DEPLOYMENT.md#5-smoke-test).

## 6. CI

| Workflow | When | What |
|----------|------|------|
| `CI` (`.github/workflows/ci.yml`) | PRs into `main`/`develop`, pushes to `develop` | `terraform fmt -check -recursive`, `init -backend=false`, `validate` |
| `PR checks` (`.github/workflows/pr-checks.yml`) | PRs into `main`/`develop` | `pr_checks.py` and gitleaks |

## 7. Test data

None.
