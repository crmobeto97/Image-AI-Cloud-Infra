# Security — Image-AI-Cloud-Infra

## 1. Secrets

- AWS credentials only in the environment of the tooling container; never in the repository.
- Variable values (including the key pair name and the instance profile) only in untracked `*.tfvars` files.
- State files are local and ignored by git; they can contain sensitive values.
- This repository is public: see [AGENTS.md §1.4](../AGENTS.md#14-public-repository).

## 2. Access

- Instances are reachable through SSM Session Manager (the user data installs the SSM agent) and SSH with the configured key pair.
- The security group allows inbound 8000 and 3000 from anywhere and all outbound traffic.

## 3. Security checks

- `pr-checks` workflow: blocks secret files (`.env`, keys, real `*.tfvars`) and runs gitleaks on every PR.
- CI: `tests/test_supply_chain.py`, Terraform installed from `terraform_SHA256SUMS` after `sha256sum -c`, `terraform fmt -check`, `init -lockfile=readonly` and `validate`.
- Terraform supply chain: exact Terraform and provider pins, a committed `.terraform.lock.hcl` and checksum-only installs ([§5](#5-terraform-supply-chain-freeze-hcsec-2026-64)); the pins are guarded by `tests/test_supply_chain.py` ([TESTING.md](TESTING.md#2-strategy-and-rules)).
- GitHub Actions: `actions/checkout` is pinned by full commit SHA.

## 4. Known gaps

| Gap | Impact | Status |
|-----|--------|--------|
| Ports 8000 and 3000 open to `0.0.0.0/0`, plain HTTP | Public, unencrypted access to the applications | Open |
| Local Terraform state | No locking or shared history; state can be lost | Open |
| Second instance uses a fixed AMI ID and instance type | Drifts from the AMI lookup used by the first instance | Open |
| User data deploys whatever is on `main` at boot time | Deployments are not pinned to a release tag | Open |
| Terraform and AWS provider upgrades frozen until HashiCorp's all-clear ([§5](#5-terraform-supply-chain-freeze-hcsec-2026-64)) | Fixes in newer Terraform or provider releases are not picked up | Open (freeze in force) |
| The tooling image downloads the AWS CLI without verifying its signature or checksum | A tampered download would run with the AWS credentials of the container | Open |

## 5. Terraform supply-chain freeze (HCSEC-2026-64)

Status: **open**, freeze in force. Reviewed: 2026-12-15. Rule: [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze).

### 5.1 What happened

On 2026-12-05 HashiCorp detected malicious activity in its CI systems and opened an investigation, published as [HCSEC-2026-64](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844). HashiCorp reports that its review found no evidence that published releases or its release-signing key were compromised, but its overall investigation is not closed. A third-party analysis ([Aikido](https://aikido.dev/blog/stolen-hashicorp-release-keys-users-at-risk)) reports that release-signing secrets were likely exposed. If they were, a malicious Terraform binary or provider could carry a valid HashiCorp signature, so a signature check alone no longer proves a download is genuine.

HashiCorp's recommendations: pin Terraform dependencies with dependency lock files, get providers through official channels (the Terraform Registry), and temporarily avoid automated upgrades of Terraform, providers and other HashiCorp software.

| Date (UTC) | Event |
|------------|-------|
| 2026-12-05 | HashiCorp detects malicious activity in its CI systems |
| 2026-12-07 | HCSEC-2026-64 published; new releases restricted; recommendations above |
| 2026-12-08 | Update: no evidence that the signing key was exfiltrated; the overall investigation is not complete |
| 2026-12-09 | Unauthorized access to HCP Terraform; the service is suspended (this repository does not use HCP Terraform) |
| 2026-12-15 | HCP Terraform restored; this repository pinned and frozen (this section) |

### 5.2 Exposure of this repository

Up to and including release 1.1.1, nothing kept a newer HashiCorp release out:

- `main.tf` had no `required_version` and no version for the `aws` provider, and `.gitignore` ignored `.terraform.lock.hcl`, so every `terraform init` resolved the newest provider release;
- CI installed the latest Terraform release with `hashicorp/setup-terraform@v3` and ran `init` without a lock file;
- the tooling `Dockerfile` installed the latest Terraform package from the HashiCorp apt repository, trusted through HashiCorp's signing key;
- Dependabot tracked the `terraform` ecosystem, and its grouped update proposed `hashicorp/setup-terraform` v4.

Evidence (2026-12-15): the `CI` workflow last ran on 2026-11-30, so no CI run installed Terraform or a provider after the incident. Builds of the tooling image and local `terraform init` runs are not recorded in the repository; rebuild the image from this version and delete any local `.terraform/` created before it.

### 5.3 What is pinned

| Artifact | Version | Published | Pinned in |
|----------|---------|-----------|-----------|
| Terraform | 1.17.2 | 2026-11-11 | `terraform_SHA256SUMS`, `Dockerfile` (`ARG TERRAFORM_VERSION`), `required_version = "= 1.17.2"` |
| `hashicorp/aws` provider | 6.74.0 | 2026-11-23 | `required_providers` (`= 6.74.0`), `.terraform.lock.hcl` |
| `actions/checkout` | v7.0.1, by commit SHA | 2026-07-20 | `.github/workflows/*.yml` |

Both HashiCorp artifacts were published before the incident. On 2026-12-15:

- the two lines of `terraform_SHA256SUMS` (linux `amd64` and `arm64`) were equal to the official `terraform_1.17.2_SHA256SUMS`, published on 2026-11-11, before the incident;
- the 16 `zh:` hashes for `hashicorp/aws` 6.74.0 in `.terraform.lock.hcl` match HashiCorp's official `terraform-provider-aws_6.74.0_SHA256SUMS`, published on 2026-11-23, before the incident (15 platform ZIPs plus the release's `manifest.json`). The lock was created once with `terraform init -backend=false` inside the checksum-verified tooling image, as an approved exception to the freeze.

### 5.4 Mitigations

| Path a compromised release could take | Before | After |
|---------------------------------------|--------|-------|
| `terraform init` (local or CI) | Newest `aws` provider, no lock | `aws = "= 6.74.0"`, committed lock; CI runs `init -lockfile=readonly`, which fails instead of changing a version or a hash |
| Terraform in CI | `hashicorp/setup-terraform@v3`, latest release | The version in `terraform_SHA256SUMS`, downloaded from `releases.hashicorp.com` and checked with `sha256sum -c` |
| Terraform in the tooling image | HashiCorp apt repository, latest package | The same zip and `sha256sum -c` check; the build fails on a mismatch |
| Terraform version drift | None | `required_version = "= 1.17.2"` |
| Automated upgrades | Dependabot `terraform` ecosystem | Removed from `.github/dependabot.yml` |
| Regressions | None | `tests/test_supply_chain.py` in CI ([TESTING.md](TESTING.md#2-strategy-and-rules)) |
| People and agents | None | Freeze rule in [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze) |

A SHA-256 recorded before the incident is what protects these installs: unlike a signature, it does not depend on HashiCorp's signing key.

### 5.5 Closing criterion

The freeze ends when HashiCorp updates HCSEC-2026-64 to say that the overall investigation is complete, or that its recommendations (lock files, no automated upgrades) no longer apply. Then, in one change and with the owner's approval:

1. Choose the new versions and copy their linux `amd64` and `arm64` lines from the official `terraform_<version>_SHA256SUMS` into `terraform_SHA256SUMS`; set `ARG TERRAFORM_VERSION` in the `Dockerfile` and `required_version` in `main.tf`.
2. Set the new exact provider version in `required_providers`, rebuild the tooling image and rewrite the lock in it with `terraform init -upgrade -backend=false -input=false`; review the lock diff.
3. Run every check in [TESTING.md](TESTING.md#4-how-to-run).
4. Remove the freeze from [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze), decide whether Dependabot tracks `terraform` again, mark this section as closed and update [DECISIONS.md](DECISIONS.md) and the known gap in [§4](#4-known-gaps).

Keep the exact pins, the committed lock, `-lockfile=readonly` in CI and the checksum-verified installs after the freeze: they are cheap and they keep upgrades reviewed.

### 5.6 Sources

- HashiCorp, [HCSEC-2026-64 — Security update regarding HashiCorp CI systems](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844) (official; read on 2026-12-15, last update 2026-12-15).
- Aikido, [Stolen HashiCorp release keys: users at risk](https://aikido.dev/blog/stolen-hashicorp-release-keys-users-at-risk) (third party).

## 6. Reporting a vulnerability

Open a GitHub security advisory in this repository (Security → Report a vulnerability). Do not open a public issue.
