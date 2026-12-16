# Configuration — Image-AI-Cloud-Infra

## 1. Terraform variables

Values come from an **untracked** variables file (for example `vars/0-dev/terraform.tfvars`, ignored by git). Never commit real values.

| Variable | Purpose | Example |
|----------|---------|---------|
| `region` | AWS region | TBD |
| `availability_zones` | AZs for the subnets | TBD |
| `static_tags` | Tags on every resource; must contain `application` (used in the resource prefix) | `{ application = "image-ai" }` |
| `environment_names` | Workspace → environment name (default: dev, qa, stg, prod) | default |
| `vpc_cidr_block`, `public_subnet_cidr_blocks`, `db_subnet_cidr_blocks` | Network ranges | `10.0.0.0/16`, … |
| `create_nat_gateway`, `create_s3_endpoint`, `create_secrets_manager_endpoint`, `create_cloudwatch_logs_endpoint` | Optional network resources | `false` |
| `instance_tenancy`, `enable_dns_support`, `enable_dns_hostnames`, `domain`, `destination_cidr_block`, `map_public_ip_on_launch` | VPC and routing options | TBD |
| `ingress_*_nacl_*`, `egress_*_nacl_*` | NACL rules for the public and db subnets | TBD |
| `instance_type`, `volume_size_1`, `private_ip` | EC2 sizing and addressing | TBD |
| `key_name`, `iam_instance_profile` | SSH key pair and instance role (**private**: only in the tfvars file) | `<key-pair-name>`, `<instance-profile>` |

## 2. Configuration files

| File | Purpose |
|------|---------|
| `variables.tf`, `modules/*/variables.tf` | Variable declarations |
| `tf_templates/userdata.sh` | EC2 bootstrap; writes the UI `.env` with the instance's public IP |
| `Dockerfile` | Tooling image (Terraform + AWS CLI); `ARG TERRAFORM_VERSION` must match `terraform_SHA256SUMS` |
| `terraform_SHA256SUMS` | Official SHA-256 checksums (linux `amd64`, `arm64`) of the pinned Terraform release, used by the `Dockerfile` and CI |
| `main.tf` (`terraform` block) | `required_version` and `required_providers`, exact versions (`= x.y.z`) |
| `.terraform.lock.hcl` | Committed provider lock; `init` runs with `-lockfile=readonly`. Never edit or regenerate it during the freeze ([AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze)) |

## 3. Secrets

- AWS credentials come from the environment of the tooling container (`aws configure` or environment variables); never from files in the repository.
- `*.tfvars`, `*.tfstate*`, `.env`, `.env.*`, `*.pem` and `*.key` are ignored by git.
