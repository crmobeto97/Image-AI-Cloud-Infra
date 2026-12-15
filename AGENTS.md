# AGENTS.md — Image-AI-Cloud-Infra

> **Read this document before anything else.** It holds every rule for working in this repository.

## 1. Working rules

These rules apply to every task in this repository (people and AI agents).

### 1.1 Language

- Commit messages and documentation (README, AGENTS, `docs/`, code comments) are in **English**.

### 1.2 Commits

[Conventional Commits](https://www.conventionalcommits.org/): `<type>(<optional scope>): <summary>`.

- Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `perf`, `build`, `revert`.
- One logical change per commit; summary in imperative mood, lowercase, no trailing period, at most 72 characters.
- A `fix` commit ships with a regression test.

### 1.3 Git flow

1. **One branch per task**, created from `develop`: `<type>/<short-kebab-description>`
   (`feature/`, `fix/`, `docs/`, `chore/`, `ci/`, `refactor/`, `test/`, `perf/`, `build/`, `hotfix/`).
   Never work directly on `develop` or `main`.
2. **Merge locally** into `develop` with `git merge --no-ff <branch>` once the checks pass, then delete the branch.
3. **Run `.github/scripts/pr_checks.py` locally**: on the work branch before merging into `develop`,
   and as the release PR (`develop` → `main`) before every push. It must exit with code `0`
   ([commands](docs/COMMANDS.md#2-day-to-day-work)).
4. **Push only on "Close the changes"** ("Cerrar los cambios"): then push `develop`.
   Work branches are not pushed and no pull requests go into `develop`.
5. **`main` changes only through a pull request** `develop` → `main`, merged with a merge commit.
   Never push or force-push to `main`; never force-push `develop`.
6. **After the release PR is merged**: annotated tag `vX.Y.Z` on the merge commit in `main` and a
   GitHub Release with the [CHANGELOG](docs/CHANGELOG.md) entry.

### 1.4 Public repository

This repository is **public**. Never commit, in code, docs, tests or commit messages:

- credentials, tokens, keys, `.env` files, `*.tfvars` or Terraform state;
- real IP addresses, AWS account IDs, ARNs, key pair names or instance profiles;
- personal data: emails, full names, local paths (`/home/<user>`, `C:\Users\<user>`).

Write `TBD` or a placeholder such as `<backend-host>` instead. The `pr-checks` workflow runs gitleaks on every PR.

## 2. Start of session

1. Read [docs/STATUS.md](docs/STATUS.md): current state, next step, blockers.
2. Check it against git: `git status` and `git log -5`.
3. Use the commands in [docs/COMMANDS.md](docs/COMMANDS.md); don't invent new ones.

## 3. Project overview

Terraform configuration that creates the AWS infrastructure of Image-AI: a VPC with public and database subnets, routing, NACLs, optional NAT gateway and VPC endpoints, a security group for ports 8000 and 3000, and EC2 instances. The first instance's user data installs Docker, clones `main` of [Image-AI-Backend](https://github.com/crmobeto97/Image-AI-Backend) and [Image-AI-UI](https://github.com/crmobeto97/Image-AI-UI), and builds and runs both containers. Terraform runs inside the Docker image defined in this repository.

Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 4. Folder layout

```
Image-AI-Cloud-Infra/
├── .github/            # PR template, pr-checks + CI workflows, dependabot
├── docs/               # project documentation
├── modules/
│   ├── network/        # VPC, subnets, routes, NACLs, NAT, endpoints, security group
│   └── compute/        # EC2 instances and EBS volume
├── tests/              # supply-chain pins regression test (Python unittest)
├── tf_templates/       # EC2 user data (userdata.sh) and SSM/cloud-init notes
├── main.tf             # Terraform and provider pins, provider, locals and module wiring
├── variables.tf        # root variables (values come from an untracked *.tfvars file)
├── .terraform.lock.hcl # committed provider lock (hashes of the pinned AWS provider)
├── terraform_SHA256SUMS # official checksums of the pinned Terraform release
├── Dockerfile          # Terraform + AWS CLI tooling image
├── AGENTS.md
├── CLAUDE.md
└── README.md
```

## 5. Build, test and lint

[docs/COMMANDS.md](docs/COMMANDS.md) is the **quick reference** for day-to-day commands. It is **not** the source of truth: for details go to the [README](README.md#quick-start), [TESTING](docs/TESTING.md), [DEPLOYMENT](docs/DEPLOYMENT.md) or [TROUBLESHOOTING](docs/TROUBLESHOOTING.md). A new command goes into its source document **and** into COMMANDS, in the same commit.

| Task | Where |
|------|-------|
| Day-to-day Git flow | [docs/COMMANDS.md §2](docs/COMMANDS.md#2-day-to-day-work) |
| Tooling container | [docs/COMMANDS.md §3](docs/COMMANDS.md#3-run-locally) |
| Supply-chain test, fmt and validate | [docs/COMMANDS.md §4](docs/COMMANDS.md#4-tests-and-qa) |
| Plan and apply | [docs/COMMANDS.md §5](docs/COMMANDS.md#5-deploy) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |

All checks must pass before merging into `develop`. Rules: [docs/TESTING.md](docs/TESTING.md).

## 6. Code style

- Language / version: Terraform **1.17.2** (`required_version = "= 1.17.2"`, checksums in `terraform_SHA256SUMS`) with the HashiCorp AWS provider **6.74.0** (`version = "= 6.74.0"`, hashes in the committed `.terraform.lock.hcl`). The tooling image and CI install exactly that Terraform release, verified by checksum ([§7.1](#71-terraform-supply-chain-freeze)).
- Formatter: `terraform fmt -recursive`; `terraform fmt -check -recursive` must pass.
- Naming: resources named with `local.resource_prefix` (`<application tag>-<workspace>`); variables in `snake_case` with a `description`.
- Shell (`tf_templates/userdata.sh`): it is rendered with `templatefile`, so never use `${...}` for shell variables there; use `$VAR` or `$(...)`.

## 7. Project-specific rules

- Variable values live only in untracked `*.tfvars` files (for example `vars/0-dev/terraform.tfvars`); never commit them, nor state files, account IDs, key pair names, instance profiles or IPs ([AGENTS.md §1.4](#14-public-repository)).
- `terraform apply` changes real AWS resources: run it only with explicit approval.
- The user data deploys `main` of the UI and backend; release this repository before (or with) a UI/backend release that changes how their images are built ([DEPLOYMENT](docs/DEPLOYMENT.md)).
- Terraform commands run inside the tooling container or a background agent, never against AWS from CI.

### 7.1 Terraform supply-chain freeze

**Terraform supply-chain freeze: HashiCorp release-key incident (2026-12-05).** On 2026-12-05 HashiCorp detected malicious activity in its CI systems ([HCSEC-2026-64](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844)). HashiCorp recommends pinning Terraform dependencies with lock files, getting providers through official channels and temporarily avoiding automated upgrades of Terraform, providers and other HashiCorp software; its overall investigation is not closed. A third-party analysis ([Aikido](https://aikido.dev/blog/stolen-hashicorp-release-keys-users-at-risk)) reports that release-signing secrets were likely exposed. Details and what changed: [docs/SECURITY.md §5](docs/SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64).

**Until HashiCorp publishes its official all-clear, do not run any of these without explicit approval from the repository owner:**

- `terraform init -upgrade`, `terraform get -update`, `terraform providers lock`, `terraform providers mirror`;
- `terraform init` without the committed `.terraform.lock.hcl` (CI always uses `-lockfile=readonly`);
- deleting or hand-editing `.terraform.lock.hcl`; changing `required_version` or `required_providers`;
- installing or upgrading Terraform, Vault, Consul, Packer or any HashiCorp CLI (`apt` from `apt.releases.hashicorp.com`, `brew upgrade`, `tfenv`/`tfswitch install latest`, `hashicorp/setup-terraform` or a `hashicorp/terraform` Docker image with a new or `latest` version);
- rebuilding images that install HashiCorp tools without a pinned checksum;
- merging Dependabot/Renovate bumps of `hashicorp/*` providers, `hashicorp/setup-terraform` or Terraform;
- `terraform login` or any new HCP Terraform token.

**Allowed:** `terraform init -lockfile=readonly` with the committed lock, `terraform fmt`, `validate`, `test` and `plan`.

**Approved exceptions** use only versions published before 2026-12-05, with hashes cross-checked against values recorded before that date.

**Pins** (kept in sync by `tests/test_supply_chain.py`): Terraform 1.17.2 in `terraform_SHA256SUMS`, the `Dockerfile` (`ARG TERRAFORM_VERSION`) and `required_version`; AWS provider 6.74.0 in `required_providers` and `.terraform.lock.hcl`. The freeze ends with the closing criterion in [docs/SECURITY.md §5.5](docs/SECURITY.md#55-closing-criterion).

## 8. End of task

Before merging into `develop`, update:

- [docs/STATUS.md](docs/STATUS.md): always.
- [docs/CHANGELOG.md](docs/CHANGELOG.md): under `[Unreleased]`.
- [docs/DECISIONS.md](docs/DECISIONS.md): if a decision was taken.
- The source of any command you added or changed ([README](README.md), [docs/TESTING.md](docs/TESTING.md), [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md), [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)) **and** its extract in [docs/COMMANDS.md](docs/COMMANDS.md).
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SECURITY.md](docs/SECURITY.md): if they changed.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md): **every** problem you hit, solved or not, with its full fix. Entries are never replaced.
