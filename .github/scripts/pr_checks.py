#!/usr/bin/env python3
"""Verify a pull request against this repository's rules (see AGENTS.md).

Checks what `.github/pull_request_template.md` asks for:

  1. Branch flow: work branches target `develop`; only `develop` (or `hotfix/*`) targets `main`.
  2. Commit messages: Conventional Commits, English, lowercase summary, <= 72 chars.
  3. Bug fixes (`fix` commits) include a change to a test file.
  4. `docs/CHANGELOG.md` and `docs/STATUS.md` were updated.
  5. `.env.example` changes come with a `docs/CONFIGURATION.md` change.
  6. No secret files (.env, keys, real *.tfvars) are added or modified.
  7. Every checkbox in the PR description is checked.
  8. COMMANDS format (docs/COMMANDS.md, docs/commands/*.md): one command per code block,
     no comments inside code blocks, no "&&" / ";" / "||" chains.
  9. Split docs: every file in docs/<topic-folder>/ (commands, architecture, testing,
     troubleshooting, deployment, security) is linked from its index docs/<DOC>.md.

Secret *contents* are scanned separately by gitleaks in the workflow.

Inputs (environment variables): BASE_SHA, HEAD_SHA, BASE_REF, HEAD_REF, PR_BODY.
Run locally:
  BASE_SHA=$(git merge-base develop HEAD) HEAD_SHA=HEAD BASE_REF=develop \
  HEAD_REF=$(git branch --show-current) PR_BODY="$(cat body.md)" \
  python3 .github/scripts/pr_checks.py
"""

from __future__ import annotations

import glob
import os
import re
import subprocess
import sys
from pathlib import PurePosixPath

COMMIT_TYPES = ("feat", "fix", "docs", "refactor", "test", "chore", "ci", "perf", "build", "revert")
CONVENTIONAL_RE = re.compile(
    r"^(?P<type>" + "|".join(COMMIT_TYPES) + r")(?:\([a-z0-9._/-]+\))?!?: (?P<summary>.+)$"
)
WORK_BRANCH_RE = re.compile(
    r"^(feature|fix|docs|refactor|test|chore|ci|perf|build|hotfix)/[a-z0-9._-]+$"
)
NON_ENGLISH_RE = re.compile(r"[áéíóúüñÁÉÍÓÚÜÑ¿¡]")
UNCHECKED_BOX_RE = re.compile(r"^\s*[-*]\s+\[ \]\s+(.*)$", re.MULTILINE)
MAX_SUMMARY = 72

FENCE_RE = re.compile(r"^\s*```")
QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
CHAIN_RE = re.compile(r"&&|\|\||(?<![\\$]);")
COMMENT_RE = re.compile(r"(^|\s)#")
COMMANDS_GLOBS = ("docs/COMMANDS.md", "docs/commands/*.md")

SPLIT_DOCS = (
    ("docs/COMMANDS.md", "docs/commands"),
    ("docs/ARCHITECTURE.md", "docs/architecture"),
    ("docs/TESTING.md", "docs/testing"),
    ("docs/TROUBLESHOOTING.md", "docs/troubleshooting"),
    ("docs/DEPLOYMENT.md", "docs/deployment"),
    ("docs/SECURITY.md", "docs/security"),
)

CHANGELOG = "docs/CHANGELOG.md"
STATUS = "docs/STATUS.md"
CONFIGURATION = "docs/CONFIGURATION.md"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def is_test_file(path: str) -> bool:
    p = PurePosixPath(path)
    if any(part in ("tests", "test", "__tests__", "spec") for part in p.parts[:-1]):
        return True
    name = p.name
    return (
        name.startswith("test_")
        or re.search(r"_test\.[a-z]+$", name) is not None
        or re.search(r"\.(test|spec)\.[a-z]+$", name) is not None
    )


def is_secret_file(path: str) -> bool:
    name = PurePosixPath(path).name
    if name in (".env.example", ".env.sample", ".env.template"):
        return False
    if name == ".env" or name.startswith(".env."):
        return True
    if name.endswith(".tfvars") or name.endswith(".tfvars.json"):
        return True
    if re.search(r"\.(pem|key|p12|pfx|jks)$", name):
        return True
    return name.startswith("id_rsa") or name.startswith("id_ed25519")


def check_branches(base_ref: str, head_ref: str, errors: list[str]) -> None:
    if base_ref == "main":
        if head_ref != "develop" and not head_ref.startswith("hotfix/"):
            errors.append(
                f"PRs into `main` must come from `develop` (or `hotfix/*`), not `{head_ref}`."
            )
    elif base_ref == "develop":
        if not WORK_BRANCH_RE.match(head_ref):
            errors.append(
                f"Branch `{head_ref}` must be named `<type>/<kebab-description>` "
                "(feature, fix, docs, refactor, test, chore, ci, perf, build, hotfix)."
            )


def check_commits(base: str, head: str, errors: list[str]) -> list[str]:
    """Validate commit messages; return the list of commit types found."""
    raw = git("log", "--no-merges", "--format=%h%x1f%s%x1f%b%x1e", f"{base}..{head}")
    types: list[str] = []
    for entry in filter(None, (e.strip() for e in raw.split("\x1e"))):
        sha, subject, body = (entry.split("\x1f") + ["", ""])[:3]
        m = CONVENTIONAL_RE.match(subject)
        if not m:
            errors.append(
                f"Commit {sha} `{subject}` is not a Conventional Commit "
                f"(`<type>(<scope>): <summary>`, types: {', '.join(COMMIT_TYPES)})."
            )
        else:
            types.append(m.group("type"))
            summary = m.group("summary")
            if summary[0].isupper():
                errors.append(f"Commit {sha} `{subject}`: summary must start in lowercase.")
            if summary.endswith("."):
                errors.append(f"Commit {sha} `{subject}`: summary must not end with a period.")
        if len(subject) > MAX_SUMMARY:
            errors.append(f"Commit {sha}: subject is {len(subject)} chars (max {MAX_SUMMARY}).")
        if NON_ENGLISH_RE.search(subject + body):
            errors.append(f"Commit {sha} `{subject}` looks non-English; commit messages must be in English.")
    return types


def check_files(base: str, head: str, commit_types: list[str], errors: list[str], warnings: list[str]) -> None:
    changed = [f for f in git("diff", "--name-only", f"{base}...{head}").splitlines() if f]
    touched = [f for f in git("diff", "--name-only", "--diff-filter=AMR", f"{base}...{head}").splitlines() if f]

    if CHANGELOG not in changed:
        errors.append(f"`{CHANGELOG}` was not updated.")
    if STATUS not in changed:
        errors.append(f"`{STATUS}` was not updated.")
    if any(PurePosixPath(f).name == ".env.example" for f in changed) and CONFIGURATION not in changed:
        errors.append(f"`.env.example` changed but `{CONFIGURATION}` was not updated.")
    if "fix" in commit_types and not any(is_test_file(f) for f in changed):
        errors.append("This PR has `fix` commits but no test file changed (regression rule, see docs/TESTING.md).")

    for f in touched:
        if is_secret_file(f):
            errors.append(f"`{f}` looks like a secret file and must not be committed.")

    for f in touched:
        if f.endswith(".md") and os.path.isfile(f):
            with open(f, encoding="utf-8", errors="replace") as fh:
                if NON_ENGLISH_RE.search(fh.read()):
                    warnings.append(f"`{f}` contains Spanish characters; documentation must be in English.")


def check_commands_format(errors: list[str]) -> None:
    """COMMANDS files: one command per code block, no comments, no chained commands."""
    files = sorted({f for pattern in COMMANDS_GLOBS for f in glob.glob(pattern)})
    for path in files:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        in_block, block_start, block = False, 0, []
        for n, line in enumerate(lines, 1):
            if FENCE_RE.match(line):
                if not in_block:
                    in_block, block_start, block = True, n, []
                else:
                    in_block = False
                    _check_block(path, block_start, block, errors)
            elif in_block:
                block.append((n, line))


def _check_block(path: str, start: int, block: list[tuple[int, str]], errors: list[str]) -> None:
    commands = 0
    continued = False
    for n, line in block:
        stripped = line.strip()
        if not stripped:
            continue
        unquoted = QUOTED_RE.sub("", stripped)
        if COMMENT_RE.search(unquoted):
            errors.append(f"{path}:{n}: comment inside a code block; move it to the sentence above the block.")
            if stripped.startswith("#"):
                continue
        if CHAIN_RE.search(unquoted):
            errors.append(f"{path}:{n}: chained commands; put each command in its own code block.")
        if not continued:
            commands += 1
        continued = stripped.endswith("\\")
    if commands > 1:
        errors.append(f"{path}:{start}: code block has {commands} commands; use one command per block.")


def check_split_docs(errors: list[str]) -> None:
    """Every topic file in a split folder must be linked from its index."""
    for index, folder in SPLIT_DOCS:
        topics = sorted(glob.glob(f"{folder}/*.md"))
        if not topics:
            continue
        if not os.path.isfile(index):
            errors.append(f"`{folder}/` exists but its index `{index}` is missing.")
            continue
        with open(index, encoding="utf-8") as fh:
            text = fh.read()
        for topic in topics:
            name = os.path.basename(topic)
            if f"{os.path.basename(folder)}/{name}" not in text:
                errors.append(f"`{topic}` is not linked from `{index}`; add it to the index or delete it.")


def check_body(body: str, errors: list[str]) -> None:
    if not body.strip():
        errors.append("The PR description is empty; use the pull request template.")
        return
    for item in UNCHECKED_BOX_RE.findall(body):
        errors.append(f"Unchecked item in PR description: \"{item.strip()}\" (check it or mark it N/A).")


def report(errors: list[str], warnings: list[str]) -> None:
    for w in warnings:
        print(f"::warning::{w}")
    for e in errors:
        print(f"::error::{e}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        lines = ["## PR checks", ""]
        lines += [f"- ❌ {e}" for e in errors] or ["- ✅ All checks passed."]
        lines += [f"- ⚠️ {w}" for w in warnings]
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")

    print(f"\n{len(errors)} error(s), {len(warnings)} warning(s).")


def main() -> int:
    base = os.environ["BASE_SHA"]
    head = os.environ["HEAD_SHA"]
    base_ref = os.environ.get("BASE_REF", "")
    head_ref = os.environ.get("HEAD_REF", "")
    body = os.environ.get("PR_BODY", "")

    errors: list[str] = []
    warnings: list[str] = []

    check_branches(base_ref, head_ref, errors)
    commit_types = check_commits(base, head, errors)
    check_files(base, head, commit_types, errors, warnings)
    check_commands_format(errors)
    check_split_docs(errors)
    check_body(body, errors)

    report(errors, warnings)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
