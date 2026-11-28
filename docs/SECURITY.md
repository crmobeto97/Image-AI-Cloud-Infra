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
- CI: `terraform fmt -check` and `validate`.

## 4. Known gaps

| Gap | Impact | Status |
|-----|--------|--------|
| Ports 8000 and 3000 open to `0.0.0.0/0`, plain HTTP | Public, unencrypted access to the applications | Open |
| Local Terraform state | No locking or shared history; state can be lost | Open |
| Second instance uses a fixed AMI ID and instance type | Drifts from the AMI lookup used by the first instance | Open |
| User data deploys whatever is on `main` at boot time | Deployments are not pinned to a release tag | Open |

## 5. Reporting a vulnerability

Open a GitHub security advisory in this repository (Security → Report a vulnerability). Do not open a public issue.
