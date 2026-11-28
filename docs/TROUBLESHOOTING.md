# Troubleshooting — Image-AI-Cloud-Infra

Record of every known problem: symptom → cause → fix → prevention. Entries are never replaced or moved.

## 1. The UI was never deployed

- **Symptom**: nothing listens on port 3000 after the instance boots.
- **Cause**: the user data cloned a repository name that does not exist (`Image-IA-UI`).
- **Fix**: clone `Image-AI-UI` (1.1.0).
- **Prevention**: check `/var/log/cloud-init-output.log` after every user data change.

## 2. Application images fail to build with `invalid reference format`

- **Symptom**: `failed to parse stage name "node:-slim"` (or `"python:-slim"`) in the cloud-init log.
- **Cause**: the UI and backend Dockerfiles require `NODE_VERSION` / `PYTHON_VERSION` build args (UI and backend 2.0.0).
- **Fix**: this repository 1.1.0 or newer passes them from `.nvmrc` and `.python-version`.

## 3. CI fails on `terraform fmt -check`

- **Symptom**: the `Check formatting` step exits with code 3 and lists files.
- **Cause**: files not formatted with `terraform fmt`.
- **Fix**: run `terraform fmt -recursive` and commit the result.

## 4. Release PR into `main` cannot be merged

- **Symptom**: `gh pr merge` fails with "the base branch policy prohibits the merge".
- **Cause**: the `main` ruleset requires one code-owner approval.
- **Fix**: the repository owner merges the PR (admin bypass) in GitHub. Tag only after the PR shows `MERGED`.

## 5. Inspecting the user data on an instance

- Read `/var/log/cloud-init-output.log` and `/var/log/cloud-init.log`, run `systemctl status cloud-init`, and fetch the rendered user data from the instance metadata service (see [COMMANDS §6](COMMANDS.md#6-troubleshooting)).
