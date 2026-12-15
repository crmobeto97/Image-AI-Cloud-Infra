# Status — Image-AI-Cloud-Infra

_Last updated: 2026-12-15_

## Current state

| Component | State | Notes |
|-----------|-------|-------|
| Network module | working | `terraform validate` passes |
| Compute module + user data | working | Deploys UI and backend from `main`; passes the runtime version build args since 1.1.0 |
| CI / PR checks | in progress | CI now runs the supply-chain test, installs Terraform from `terraform_SHA256SUMS` and runs `init -lockfile=readonly`; first run on the next push of `develop` |
| Terraform supply chain | frozen | Terraform 1.17.2 and `hashicorp/aws` 6.74.0 pinned exactly, lock committed, checksum-verified installs; freeze until HashiCorp's all-clear ([SECURITY.md §5](SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64)) |
| Documentation | working | Repository rules and `docs/` added |

## Next step

- "Close the changes": push `develop` and check that the `CI` run passes the checksum step and logs `Reusing version 6.74.0 of hashicorp/aws from the dependency lock file`.
- Close the grouped Dependabot PR #3: its `hashicorp/setup-terraform` v4 bump is rejected by the freeze, and its `actions/checkout` v7 bump is already applied by commit SHA.
- Watch HCSEC-2026-64 for HashiCorp's all-clear, then lift the freeze as described in [SECURITY.md §5.5](SECURITY.md#55-closing-criterion).
- Run the new `CI` and `PR checks` workflows on the next release PR and mark them as required checks.
- Consider a remote state backend and pinning deployments to release tags ([SECURITY.md](SECURITY.md#4-known-gaps)).

## Blockers

- None.

## Implemented locally, not deployed

- Terraform supply-chain hardening (2026-12-15): rebuild the tooling image after pulling it.

## Session log

### 2026-12-15

- HashiCorp CI incident (HCSEC-2026-64): found this repository exposed (no lock, unversioned AWS provider, latest Terraform in CI and in the image, Dependabot on `terraform`). The `CI` workflow last ran on 2026-11-30, before the incident.
- Pinned Terraform 1.17.2 and `hashicorp/aws` 6.74.0 (both published before the incident), committed the lock, installed Terraform only from `terraform_SHA256SUMS`, removed `hashicorp/setup-terraform` and the HashiCorp apt repository, dropped the Dependabot `terraform` ecosystem, pinned `actions/checkout` v7.0.1 by SHA, added `tests/test_supply_chain.py` and the freeze rule (AGENTS.md §7.1).
- Checked: the lock's 16 `zh:` hashes for `hashicorp/aws` 6.74.0 match HashiCorp's official provider SHA256SUMS; `terraform_SHA256SUMS` equals the official `terraform_1.17.2_SHA256SUMS`.
- Verified: the image build passes `sha256sum -c` and fails with one flipped hex digit (the CI install step too); in the image, `fmt -check -recursive`, `init -backend=false -input=false -lockfile=readonly` (reused 6.74.0 from the lock, lock unchanged) and `validate` pass; the new test passes (11/11) and fails on `develop` (11/11), and each guard fails on its own single mutation.

### 2026-11-29

- Released 1.1.1 (repository rules, docs, CI, PR checks, Dependabot, `.gitignore` hardening).

### 2026-11-28

- Released 1.0.0 and 1.1.0 (UI repository name fix, runtime version build args).
- Adopted the repository rules and documentation, CI, PR checks and Dependabot; formatted the Terraform files; hardened `.gitignore`.
