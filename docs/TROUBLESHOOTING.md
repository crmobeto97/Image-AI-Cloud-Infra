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

## 6. Supply-chain test fails with `.terraform.lock.hcl is not tracked by git`

- **Symptom**: `test_lock_file_is_committed` fails with `AssertionError: 1 != 0 : .terraform.lock.hcl is not tracked by git` (seen on 2026-12-15, before the lock was committed).
- **Cause**: the lock file exists in the working tree but was never committed. Up to 1.1.1, `.gitignore` ignored it, so `git add` skipped it.
- **Fix**: commit `.terraform.lock.hcl`. `git check-ignore --no-index -v .terraform.lock.hcl` must print nothing; if it prints a rule, remove that rule (also check your global git excludes file).
- **Prevention**: the test also fails if `.gitignore` ignores the lock again. Never regenerate the lock to make the test pass during the freeze ([AGENTS.md §7.1](../AGENTS.md#71-terraform-supply-chain-freeze)).

## 7. `tests/__pycache__/` shows up as untracked

- **Symptom**: `git status` lists `tests/__pycache__/` after running `python3 -m unittest discover -s tests -v` on the host (2026-12-15).
- **Cause**: Python writes bytecode next to the test module; `.gitignore` had no Python rules.
- **Fix**: `.gitignore` ignores `__pycache__/` and `*.pyc` since this change. The container command in [TESTING.md §4.1](TESTING.md#41-supply-chain-test) mounts the repository read-only, so it writes nothing.

## 8. Tooling image build or CI fails at `sha256sum -c`

- **Symptom**: `docker build` (or the CI step "Install Terraform (checksum-verified)") stops with `terraform_1.17.2_linux_amd64.zip: FAILED` and `sha256sum: WARNING: 1 computed checksum did NOT match`. If the version or architecture has no line in the file, `sha256sum` reports `no properly formatted checksum lines found` instead.
- **Cause**: the downloaded zip differs from the checksum committed in `terraform_SHA256SUMS`: a corrupted or tampered download, an edited `terraform_SHA256SUMS`, or an `ARG TERRAFORM_VERSION` / architecture not listed there. Reproduced on purpose on 2026-12-15 by flipping one hex digit of the `amd64` line: both the image build and the CI step failed, as intended.
- **Fix**: do not bypass the check or edit the checksum to match the download. Compare `terraform_SHA256SUMS` with the official `terraform_<version>_SHA256SUMS` and with values recorded before 2026-12-05, and treat a real mismatch as a security incident ([SECURITY.md §5](SECURITY.md#5-terraform-supply-chain-freeze-hcsec-2026-64)).
- **Prevention**: change `terraform_SHA256SUMS` only as described in [SECURITY.md §5.5](SECURITY.md#55-closing-criterion).

## 9. Tooling image time zone is `AmericaMexico_City` (open)

- **Symptom**: inside the tooling image `TZ` is `AmericaMexico_City`, so the clock falls back to UTC (noticed in the image history on 2026-12-15).
- **Cause**: the `Dockerfile` sets `ENV TZ=America\Mexico_City` with a backslash; Docker drops it.
- **Fix**: not fixed yet; the value should be `America/Mexico_City`. Terraform does not depend on it.
