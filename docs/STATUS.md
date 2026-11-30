# Status — Image-AI-Cloud-Infra

_Last updated: 2026-11-29_

## Current state

| Component | State | Notes |
|-----------|-------|-------|
| Network module | working | `terraform validate` passes |
| Compute module + user data | working | Deploys UI and backend from `main`; passes the runtime version build args since 1.1.0 |
| CI / PR checks | in progress | Workflows added; first run on the next PR |
| Documentation | working | Repository rules and `docs/` added |

## Next step

- Run the new `CI` and `PR checks` workflows on the next release PR and mark them as required checks.
- Consider a remote state backend and pinning deployments to release tags ([SECURITY.md](SECURITY.md#4-known-gaps)).

## Blockers

- None.

## Implemented locally, not deployed

- None.

## Session log

### 2026-11-29

- Released 1.1.1 (repository rules, docs, CI, PR checks, Dependabot, `.gitignore` hardening).

### 2026-11-28

- Released 1.0.0 and 1.1.0 (UI repository name fix, runtime version build args).
- Adopted the repository rules and documentation, CI, PR checks and Dependabot; formatted the Terraform files; hardened `.gitignore`.
