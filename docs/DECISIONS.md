# Decisions — Image-AI-Cloud-Infra

Dated log of technical and process decisions. Newest first.

## 2026-12-15 — Terraform supply-chain freeze

- **Decision**: until HashiCorp's all-clear on [HCSEC-2026-64](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844), Terraform and the AWS provider stay pinned to exact versions published before the 2026-12-05 incident (Terraform 1.17.2, `hashicorp/aws` 6.74.0). `.terraform.lock.hcl` is committed, CI runs `terraform init -lockfile=readonly`, Dependabot no longer tracks the `terraform` ecosystem, and the commands listed in [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze) need the owner's explicit approval.
- **Reason**: HashiCorp's CI systems were compromised and release-signing secrets were likely exposed, so a new release cannot be trusted on its signature alone. HashiCorp recommends lock files and no automated upgrades until its investigation closes.
- **Consequences**: no Terraform or provider upgrades until the closing criterion in [SECURITY.md §5.5](SECURITY.md#55-closing-criterion) is met; `tests/test_supply_chain.py` fails if the pins drift.
- **Supersedes**: the `terraform` part of "Dependabot for Terraform providers and actions only" (2026-11-28).

## 2026-12-15 — Terraform installed only from a committed checksum

- **Decision**: the tooling image and CI download the official Terraform zip from `releases.hashicorp.com` and verify it with `sha256sum -c` against `terraform_SHA256SUMS`, committed in this repository. No HashiCorp apt repository, no `hashicorp/setup-terraform` and no `hashicorp/terraform` image.
- **Reason**: the apt repository and `hashicorp/setup-terraform` install whatever HashiCorp publishes, trusting its signing key, which is the asset at risk. A hash recorded before the incident does not depend on that key.
- **Alternatives considered**: `hashicorp/setup-terraform` pinned by commit SHA (still downloads a release that is trusted on HashiCorp's infrastructure alone); a `hashicorp/terraform` image pinned by digest (the digest cannot be cross-checked against values recorded before the incident).

## 2026-12-15 — GitHub Actions pinned by commit SHA

- **Decision**: `actions/checkout` is pinned to the full commit SHA of v7.0.1 (with the tag in a comment) in every workflow, after checking the SHA against the tag in the upstream repository.
- **Reason**: a tag can be moved; a commit SHA cannot. It also keeps the only useful part of the grouped Dependabot update that bumped `hashicorp/setup-terraform`, which the freeze rejects.

## 2026-11-28 — Self-contained AGENTS.md

- **Decision**: `AGENTS.md` holds every working rule (git flow, commits, documentation, public repository rules) and is the only place where they are defined.

## 2026-11-28 — CI without AWS credentials

- **Decision**: CI runs `terraform fmt -check`, `init -backend=false` and `validate` only; `plan` and `apply` stay manual.
- **Reason**: no AWS credentials in a public repository's CI.

## 2026-11-28 — Dependabot for Terraform providers and actions only

- **Decision**: Dependabot tracks `terraform` and `github-actions` in one weekly grouped PR into `develop`; the tooling `Dockerfile` is not tracked.
- **Superseded** on 2026-12-15 for `terraform`: the ecosystem was removed during the Terraform supply-chain freeze (see above).

## 2026-11-28 — Runtime versions read from the application repositories

- **Decision**: the user data passes `NODE_VERSION` from the UI's `.nvmrc` and `PYTHON_VERSION` from the backend's `.python-version` to `docker build`; this repository does not duplicate them.
- **Consequences**: release this repository before (or with) application releases that change their Dockerfiles.
