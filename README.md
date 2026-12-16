# Image-AI-Cloud-Infra

Terraform configuration for the AWS infrastructure of Image-AI: network (VPC, subnets, routing, NACLs, security group) and EC2 instances whose user data deploys [Image-AI-Backend](https://github.com/crmobeto97/Image-AI-Backend) and [Image-AI-UI](https://github.com/crmobeto97/Image-AI-UI).

## Table of contents

- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Configuration](#configuration)
- [Quick start](#quick-start)
- [Documentation](#documentation)
- [License](#license)

---

## Tech stack

Terraform 1.17.2 (HashiCorp AWS provider 6.74.0, exact pins during the [supply-chain freeze](docs/SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64)) · AWS (VPC, EC2, EBS, NAT gateway, VPC endpoints, SSM) · Docker (tooling image with Terraform and the AWS CLI) · Bash (EC2 user data).

## Project structure

```
Image-AI-Cloud-Infra/
├── modules/
│   ├── network/        # VPC, subnets, routes, NACLs, NAT, endpoints, security group
│   └── compute/        # EC2 instances and EBS volume
├── tests/
│   └── test_supply_chain.py  # guards the Terraform and provider pins
├── tf_templates/
│   ├── userdata.sh     # EC2 bootstrap: Docker, SSM agent, backend and UI containers
│   └── review-ssm-init.md
├── main.tf             # Terraform and provider pins, provider, locals and module wiring
├── variables.tf        # root variables
├── .terraform.lock.hcl # committed provider lock
├── terraform_SHA256SUMS # checksums of the pinned Terraform release
└── Dockerfile          # tooling image
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Configuration

Variable values go in an **untracked** variables file per environment, for example `vars/0-dev/terraform.tfvars` (`*.tfvars` is ignored by git). The list of variables and what each one does: [docs/CONFIGURATION.md](docs/CONFIGURATION.md). AWS credentials come from the environment of the tooling container, never from the repository.

Each environment is a Terraform workspace (`dev`, `qa`, `stg`, `prod`); its name feeds the tags and the resource prefix.

## Quick start

1. Build the tooling image (the build downloads Terraform 1.17.2 and fails unless it matches `terraform_SHA256SUMS`):

   ```bash
   docker build . -t terraform-1
   ```

2. Open a shell with the repository mounted (AWS credentials must be available inside, for example with `aws configure`):

   ```bash
   docker run -it --rm --name infra -v "$(pwd)":/home/realtime terraform-1 bash
   ```

3. Inside the container. ⚠️ **Terraform supply-chain freeze** ([AGENTS.md §7.1](AGENTS.md#71-terraform-supply-chain-freeze)): always run `terraform init -lockfile=readonly`, so Terraform installs only the provider versions and hashes in the committed `.terraform.lock.hcl`; never add `-upgrade` nor delete or edit the lock without the owner's approval.

   ```bash
   cd /home/realtime
   terraform init -lockfile=readonly
   terraform workspace new dev
   terraform workspace select dev
   terraform plan -var-file=./vars/0-dev/terraform.tfvars
   ```

4. Apply only after reviewing the plan (this creates real AWS resources):

   ```bash
   terraform apply -var-file=./vars/0-dev/terraform.tfvars
   ```

The first instance deploys the backend (port 8000) and the UI (port 3000) on boot. Full procedure, smoke test and rollback: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

Flags: `--rm` removes the container when it stops, `-it` opens an interactive session, `--name` names the container, `-v <host>:<container>` mounts a folder. More: [docker container run](https://docs.docker.com/reference/cli/docker/container/run/#options).

## Documentation

- [AGENTS.md](AGENTS.md): working rules (read first)
- [Architecture](docs/ARCHITECTURE.md)
- [Commands](docs/COMMANDS.md)
- [Configuration](docs/CONFIGURATION.md)
- [Testing](docs/TESTING.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Security](docs/SECURITY.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Decisions](docs/DECISIONS.md)
- [Changelog](docs/CHANGELOG.md)
- [Status](docs/STATUS.md)

## License

[MIT](LICENSE)
