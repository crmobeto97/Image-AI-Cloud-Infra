# Architecture — Image-AI-Cloud-Infra

## 1. Overview

```
Terraform (tooling container) ──▶ AWS
  ├── module network: VPC ─ public subnets ─ internet gateway
  │                       ─ db subnets ─ (optional NAT gateway)
  │                       ─ NACLs, route tables, optional S3 / Secrets Manager / CloudWatch Logs endpoints
  │                       ─ security group: inbound 8000 (backend) and 3000 (UI), all outbound
  └── module compute: EC2 instance 1 (user data deploys backend + UI)
                      EC2 instance 2 (no user data), EBS volume
```

## 2. Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Root | `main.tf`, `variables.tf`, `.terraform.lock.hcl` | Exact Terraform and AWS provider pins, AWS provider, workspace-based environment name and tags, resource prefix, module wiring; the committed lock holds the provider hashes |
| Network module | `modules/network/` | VPC, subnets, internet gateway, NAT gateway + EIP (optional), route tables, NACLs, VPC endpoints (optional), security group |
| Compute module | `modules/compute/` | Two EC2 instances (Ubuntu 22.04 arm64 AMI lookup and a fixed AMI), EBS volume |
| User data | `tf_templates/userdata.sh` | Installs Docker and the SSM agent; clones, builds and runs Image-AI-Backend and Image-AI-UI |
| Tooling image | `Dockerfile`, `terraform_SHA256SUMS` | Ubuntu with the AWS CLI and Terraform 1.17.2, installed from the official zip after `sha256sum -c` against the committed checksums |
| Supply-chain test | `tests/test_supply_chain.py` | Fails in CI when the Terraform, provider, lock, CI or Dependabot pins drift ([SECURITY.md §5](SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64)) |

## 3. Flows

1. `terraform workspace select <env>` picks the environment (`dev`, `qa`, `stg`, `prod`); tags and the resource prefix follow it.
2. `terraform apply -var-file=<untracked tfvars>` creates the network and the instances.
3. On first boot, instance 1 runs the user data: Docker, the `image-ia` Docker network, the backend container on port 8000 and the UI container on port 3000 (its `.env` points to the instance's public IP from the metadata service).

## 4. Data

Terraform state is local (no remote backend configured) and ignored by git. Images uploaded to the backend live inside its container.

## 5. External services

| Service | Use |
|---------|-----|
| AWS (VPC, EC2, EBS, EIP, NAT, VPC endpoints, SSM) | Infrastructure |
| GitHub | The user data clones the UI and backend repositories |
