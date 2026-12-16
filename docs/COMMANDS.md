# Commands — Image-AI-Cloud-Infra

> Practical summary of the day-to-day commands. **Not the source of truth**: each section links to it.

## 1. Index

| Topic | Commands | Source of truth |
|-------|----------|-----------------|
| Day-to-day work | [§2](#2-day-to-day-work) | [AGENTS.md §1.3](../AGENTS.md#13-git-flow) |
| Tooling container | [§3](#3-run-locally) | [README](../README.md#quick-start) |
| Supply-chain test, format and validate | [§4](#4-tests-and-qa) | [TESTING.md](TESTING.md#4-how-to-run) |
| Plan and apply | [§5](#5-deploy) | [DEPLOYMENT.md](DEPLOYMENT.md) |
| Troubleshooting | [§6](#6-troubleshooting) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |

---

## 2. Day-to-day work

Source: [AGENTS.md §1.3](../AGENTS.md#13-git-flow)

### 2.1 Start a task

Switch to the integration branch.

```bash
git checkout develop
```

Download the latest changes from the remote.

```bash
git pull origin develop
```

Create the work branch for this task.

```bash
git checkout -b feature/short-description
```

### 2.2 Commit

Choose, piece by piece, which changes go into the commit.

```bash
git add -p
```

Create the commit (Conventional Commits, in English).

```bash
git commit -m "feat(scope): short summary"
```

### 2.3 Merge locally into develop

Run the checks of §4 and update `docs/STATUS.md` and `docs/CHANGELOG.md` first.

Run the PR checks on the work branch; it must exit with code `0`.

```bash
BASE_SHA=$(git merge-base develop HEAD) HEAD_SHA=HEAD BASE_REF=develop HEAD_REF=$(git branch --show-current) PR_BODY="- [x] local run" python3 .github/scripts/pr_checks.py
```

Switch to `develop`.

```bash
git checkout develop
```

Merge the work branch, keeping a merge commit.

```bash
git merge --no-ff feature/short-description
```

Delete the merged work branch.

```bash
git branch -d feature/short-description
```

### 2.4 "Close the changes"

Download the remote branches, so `origin/main` is current.

```bash
git fetch origin
```

Run the PR checks as the release PR (`develop` → `main`); it must exit with code `0`.

```bash
BASE_SHA=$(git merge-base origin/main develop) HEAD_SHA=develop BASE_REF=main HEAD_REF=develop PR_BODY="- [x] local run" python3 .github/scripts/pr_checks.py
```

Upload `develop` to the remote. Only when the user says "Close the changes".

```bash
git push origin develop
```

### 2.5 Release to main

Open the release pull request from `develop` to `main` (never push to `main`).

```bash
gh pr create --base main --head develop --title "Release vX.Y.Z" --body-file .github/pull_request_template.md
```

After the merge, download `main`.

```bash
git fetch origin
```

Create the annotated tag on the merge commit.

```bash
git tag -a vX.Y.Z -m "vX.Y.Z" origin/main
```

Upload the tag.

```bash
git push origin vX.Y.Z
```

Create the GitHub Release with the CHANGELOG entry as notes.

```bash
gh release create vX.Y.Z --verify-tag --title vX.Y.Z --notes-file release-notes.md
```

---

## 3. Run locally

Source: [README — Quick start](../README.md#quick-start)

### 3.1 Build the tooling image

Build the Terraform + AWS CLI image; the build fails unless the Terraform zip matches `terraform_SHA256SUMS`.

```bash
docker build . -t terraform-1
```

### 3.2 Open a shell

Start an interactive container with the repository mounted in `/home/realtime`.

```bash
docker run -it --rm --name infra -v "$(pwd)":/home/realtime terraform-1 bash
```

Inside the container, go to the mounted repository.

```bash
cd /home/realtime
```

---

## 4. Tests and QA

Source: [TESTING.md](TESTING.md#4-how-to-run)

Run the supply-chain pins test (Python standard library only, no Terraform needed).

```bash
python3 -m unittest discover -s tests -v
```

Or run it in a container when there is no local Python (the image has no git, so the "tracked by git" part of `test_lock_file_is_committed` is skipped).

```bash
docker run --rm -v "$PWD":/w:ro -w /w python:3.12-slim python -m unittest discover -s tests -v
```

Check the formatting of every Terraform file.

```bash
terraform fmt -check -recursive
```

Or check the formatting from the host with the tooling image (never a `hashicorp/terraform` image during the freeze).

```bash
docker run --rm -v "$PWD":/w:ro -w /w terraform-1 terraform fmt -check -recursive
```

⚠️ Initialize providers and modules without touching the state backend, only from the committed lock (supply-chain freeze, [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze): never `-upgrade`).

```bash
terraform init -backend=false -input=false -lockfile=readonly
```

Validate the configuration.

```bash
terraform validate
```

---

## 5. Deploy

Source: [DEPLOYMENT.md](DEPLOYMENT.md)

⚠️ Initialize the working directory only from the committed lock (supply-chain freeze, [AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze): never `-upgrade`).

```bash
terraform init -lockfile=readonly
```

Select the environment workspace (create it once with `terraform workspace new dev`).

```bash
terraform workspace select dev
```

Preview the changes with the untracked variables file.

```bash
terraform plan -var-file=./vars/0-dev/terraform.tfvars
```

⚠️ Create or update the AWS resources (explicit approval required).

```bash
terraform apply -var-file=./vars/0-dev/terraform.tfvars
```

---

## 6. Troubleshooting

Source: [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

On the instance, read the cloud-init output of the user data.

```bash
sudo cat /var/log/cloud-init-output.log
```

On the instance, show the user data the instance received.

```bash
curl http://169.254.169.254/latest/user-data
```
