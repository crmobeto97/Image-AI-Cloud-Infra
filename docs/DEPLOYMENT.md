# Deployment — Image-AI-Cloud-Infra

## 1. Overview

Infrastructure is created with Terraform from the tooling container. Applications are deployed by the EC2 user data, which clones **`main`** of Image-AI-Backend and Image-AI-UI on first boot.

## 2. Environments

One Terraform workspace per environment: `dev`, `qa`, `stg`, `prod` (names in `environment_names`). Each has its own untracked variables file under `vars/` (for example `vars/0-dev/terraform.tfvars`). State is local to the machine that runs Terraform.

## 3. Release order

1. Release this repository first when the user data changes how images are built (for example the `NODE_VERSION` / `PYTHON_VERSION` build args added in 1.1.0).
2. Then release Image-AI-Backend and Image-AI-UI.

## 4. Deploy

1. Build and open the tooling container ([COMMANDS §3](COMMANDS.md#3-run-locally)) with AWS credentials available in it.
2. `terraform init -lockfile=readonly`, then `terraform workspace select <env>` (`terraform workspace new <env>` the first time). ⚠️ Terraform supply-chain freeze ([AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze)): `init` only with the committed `.terraform.lock.hcl`; never `-upgrade` nor a deleted or edited lock without the owner's approval.
3. `terraform plan -var-file=./vars/<n>-<env>/terraform.tfvars` and review the plan.
4. ⚠️ `terraform apply -var-file=./vars/<n>-<env>/terraform.tfvars` (explicit approval required).

The applications are deployed when instance 1 boots. To deploy new application releases, recreate that instance (for example `terraform apply -replace=module.compute.aws_instance.insatnces_1 …`, UNVERIFIED).

## 5. Smoke test

- `http://<instance-public-ip>:8000/docs` opens the backend Swagger UI.
- `http://<instance-public-ip>:3000` opens the UI.
- If not, read `/var/log/cloud-init-output.log` on the instance (connect with SSM Session Manager).

## 6. Rollback

Revert the change in `main` through a release PR and apply again; for application rollbacks, release the previous application version to its `main` and recreate the instance. `terraform destroy` removes every resource of the workspace (⚠️ explicit approval required).
