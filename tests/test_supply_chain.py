"""Regression test: the Terraform supply-chain pins stay in sync.

Terraform, the AWS provider and the CI tooling are pinned to releases published before the
HashiCorp CI incident of 2026-12-05 (HCSEC-2026-64). See docs/SECURITY.md and the
"Terraform supply-chain freeze" rule in AGENTS.md. Every pin must agree with the others:

- terraform_SHA256SUMS lists one Terraform version, with linux amd64 and arm64 checksums;
- the Dockerfile installs that version from the zip, verified with `sha256sum -c`, and never
  from the HashiCorp apt repository;
- required_version is exactly that version; required_providers use exact versions (`= x.y.z`)
  equal to the ones in the committed .terraform.lock.hcl, for the same set of providers;
- .terraform.lock.hcl exists and is not ignored by .gitignore;
- no workflow uses hashicorp/setup-terraform, and every `terraform init` in a workflow
  uses `-lockfile=readonly` and never `-upgrade`;
- Dependabot does not update the terraform ecosystem.

Standard library only. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import fnmatch
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUMS = ROOT / "terraform_SHA256SUMS"
DOCKERFILE = ROOT / "Dockerfile"
LOCK = ROOT / ".terraform.lock.hcl"
GITIGNORE = ROOT / ".gitignore"
WORKFLOWS = ROOT / ".github" / "workflows"
DEPENDABOT = ROOT / ".github" / "dependabot.yml"

SUMS_LINE_RE = re.compile(
    r"^(?P<hash>[0-9a-f]{64})  terraform_(?P<version>\d+\.\d+\.\d+)_linux_(?P<arch>[a-z0-9]+)\.zip$"
)
EXACT_VERSION_RE = re.compile(r"^=\s*(\d+\.\d+\.\d+)$")
TERRAFORM_INIT_RE = re.compile(r"\bterraform\b(?:\s+-chdir=\S+)?\s+init\b")
DEFAULT_REGISTRY = "registry.terraform.io"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def strip_hcl_line_comments(text: str) -> str:
    return re.sub(r"(?m)^\s*(#|//).*$", "", text)


def active_dockerfile_text() -> str:
    """Dockerfile without comment lines, so a comment never satisfies or breaks a check."""
    return "\n".join(line for line in read(DOCKERFILE).splitlines() if not line.lstrip().startswith("#"))


def hcl_blocks(text: str, header: str) -> list[tuple[re.Match, str]]:
    """Return (header match, body) for every `<header> {` block, with nested braces."""
    blocks = []
    for match in re.finditer(header + r"\s*\{", text):
        depth = 0
        start = match.end() - 1
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    blocks.append((match, text[start + 1 : i]))
                    break
        else:
            raise AssertionError(f"unbalanced braces after `{match.group(0)}`")
    return blocks


def terraform_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.tf") if ".terraform" not in p.parts)


def root_terraform_files() -> list[Path]:
    return sorted(ROOT.glob("*.tf"))


def sums_entries() -> list[re.Match]:
    lines = [line for line in read(SUMS).splitlines() if line.strip()]
    entries = []
    for line in lines:
        match = SUMS_LINE_RE.match(line)
        if not match:
            raise AssertionError(f"terraform_SHA256SUMS: malformed line `{line}`")
        entries.append(match)
    return entries


def pinned_terraform_version() -> str:
    versions = {m.group("version") for m in sums_entries()}
    if len(versions) != 1:
        raise AssertionError(f"terraform_SHA256SUMS must list exactly one version, found {sorted(versions)}")
    return versions.pop()


def required_providers() -> dict[str, tuple[str, str]]:
    """Map provider address -> (local name, version constraint) from every required_providers."""
    providers: dict[str, tuple[str, str]] = {}
    for path in terraform_files():
        text = strip_hcl_line_comments(read(path))
        for _, block in hcl_blocks(text, r"\brequired_providers"):
            for entry in re.finditer(r"(?P<name>[A-Za-z0-9_-]+)\s*=\s*\{(?P<body>[^{}]*)\}", block):
                source = re.search(r'\bsource\s*=\s*"([^"]+)"', entry.group("body"))
                version = re.search(r'\bversion\s*=\s*"([^"]+)"', entry.group("body"))
                name = entry.group("name")
                address = source.group(1) if source else f"hashicorp/{name}"
                if address.count("/") == 1:
                    address = f"{DEFAULT_REGISTRY}/{address}"
                providers[f"{path.relative_to(ROOT)}:{address}"] = (name, version.group(1) if version else "")
    return providers


def lock_versions() -> dict[str, str]:
    text = read(LOCK)
    versions = {}
    for match, body in hcl_blocks(text, r'\bprovider\s+"(?P<address>[^"]+)"'):
        version = re.search(r'\bversion\s*=\s*"([^"]+)"', body)
        versions[match.group("address")] = version.group(1) if version else ""
    return versions


def is_ignored(relative_path: str) -> bool:
    """Minimal .gitignore matcher for a file at the repository root (last match wins)."""
    ignored = False
    for raw in read(GITIGNORE).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        pattern = line[1:] if negate else line
        pattern = pattern.lstrip("/")
        if pattern.endswith("/"):
            continue
        if fnmatch.fnmatchcase(relative_path, pattern):
            ignored = not negate
    return ignored


def active_workflow_lines(path: Path) -> list[str]:
    """Workflow lines without YAML comments, with shell line continuations joined."""
    lines: list[str] = []
    pending = ""
    for raw in read(path).splitlines():
        if raw.strip().startswith("#"):
            continue
        line = re.sub(r"\s+#.*$", "", raw).rstrip()
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        lines.append(pending + line)
        pending = ""
    if pending:
        lines.append(pending)
    return lines


def workflow_files() -> list[Path]:
    return sorted(list(WORKFLOWS.glob("*.yml")) + list(WORKFLOWS.glob("*.yaml")))


class TerraformChecksumFileTest(unittest.TestCase):
    def test_checksum_file_lists_one_version_for_linux_amd64_and_arm64(self) -> None:
        self.assertTrue(SUMS.is_file(), "terraform_SHA256SUMS is missing at the repository root")
        entries = sums_entries()
        version = pinned_terraform_version()
        archs = sorted(m.group("arch") for m in entries)
        self.assertEqual(archs, ["amd64", "arm64"], f"expected linux amd64 and arm64 lines for {version}")


class DockerfileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = active_dockerfile_text()

    def test_terraform_version_matches_checksum_file(self) -> None:
        self.assertTrue(SUMS.is_file(), "terraform_SHA256SUMS is missing at the repository root")
        match = re.search(r"(?m)^ARG\s+TERRAFORM_VERSION=(\S+)\s*$", self.text)
        self.assertIsNotNone(match, "Dockerfile has no `ARG TERRAFORM_VERSION=<version>`")
        self.assertEqual(match.group(1), pinned_terraform_version())

    def test_terraform_is_not_installed_from_the_apt_repository(self) -> None:
        self.assertFalse("apt.releases.hashicorp.com" in self.text, "Dockerfile uses the HashiCorp apt repository")
        self.assertIsNone(
            re.search(r"apt-get install[^\n]*\bterraform\b", self.text), "Dockerfile installs terraform with apt"
        )

    def test_terraform_zip_is_verified_with_the_committed_checksums(self) -> None:
        self.assertIsNotNone(
            re.search(r"(?m)^COPY\s+terraform_SHA256SUMS\s", self.text), "Dockerfile does not COPY terraform_SHA256SUMS"
        )
        self.assertTrue("sha256sum -c" in self.text, "Dockerfile does not verify the zip with sha256sum -c")
        self.assertTrue(
            "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/" in self.text,
            "Dockerfile does not download the pinned TERRAFORM_VERSION from releases.hashicorp.com",
        )


class TerraformPinsTest(unittest.TestCase):
    def test_required_version_is_exactly_the_pinned_version(self) -> None:
        self.assertTrue(SUMS.is_file(), "terraform_SHA256SUMS is missing at the repository root")
        expected = pinned_terraform_version()
        root_constraints = []
        for path in root_terraform_files():
            root_constraints += re.findall(
                r'\brequired_version\s*=\s*"([^"]+)"', strip_hcl_line_comments(read(path))
            )
        self.assertEqual(len(root_constraints), 1, "the root module needs exactly one required_version")
        match = EXACT_VERSION_RE.match(root_constraints[0].strip())
        self.assertIsNotNone(match, f"required_version must be exact (`= x.y.z`), got `{root_constraints[0]}`")
        self.assertEqual(match.group(1), expected)

    def test_required_providers_are_exact_and_match_the_lock_file(self) -> None:
        self.assertTrue(LOCK.is_file(), ".terraform.lock.hcl is missing; it must be committed")
        declared = required_providers()
        self.assertTrue(declared, "no required_providers block found")
        locked = lock_versions()
        declared_versions: dict[str, str] = {}
        for key, (name, constraint) in declared.items():
            match = EXACT_VERSION_RE.match(constraint.strip())
            self.assertIsNotNone(match, f"{key} ({name}) must use an exact version (`= x.y.z`), got `{constraint}`")
            address = key.split(":", 1)[1]
            previous = declared_versions.setdefault(address, match.group(1))
            self.assertEqual(previous, match.group(1), f"{address} is pinned to different versions")
        self.assertEqual(sorted(declared_versions), sorted(locked), "required_providers and the lock list different providers")
        for address, version in declared_versions.items():
            self.assertEqual(locked[address], version, f"{address}: required_providers and the lock disagree")

    def test_lock_file_is_committed(self) -> None:
        self.assertTrue(LOCK.is_file(), ".terraform.lock.hcl is missing; it must be committed")
        self.assertFalse(is_ignored(".terraform.lock.hcl"), ".gitignore must not ignore .terraform.lock.hcl")
        git = shutil.which("git")
        if git is None:
            return
        inside = subprocess.run([git, "-C", str(ROOT), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return
        # --no-index: ask whether a rule matches even though the file is already tracked.
        ignored = subprocess.run(
            [git, "-C", str(ROOT), "check-ignore", "--no-index", "-v", ".terraform.lock.hcl"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(ignored.returncode, 0, f"git ignores .terraform.lock.hcl: {ignored.stdout.strip()}")
        tracked = subprocess.run(
            [git, "-C", str(ROOT), "ls-files", "--error-unmatch", ".terraform.lock.hcl"], capture_output=True, text=True
        )
        self.assertEqual(tracked.returncode, 0, ".terraform.lock.hcl is not tracked by git")


class WorkflowsTest(unittest.TestCase):
    def test_no_workflow_uses_setup_terraform(self) -> None:
        for path in workflow_files():
            for line in active_workflow_lines(path):
                self.assertNotIn("hashicorp/setup-terraform", line, f"{path.name}: `{line.strip()}`")

    def test_every_terraform_init_uses_the_read_only_lock(self) -> None:
        inits = []
        for path in workflow_files():
            for line in active_workflow_lines(path):
                if TERRAFORM_INIT_RE.search(line):
                    inits.append((path.name, line.strip()))
        self.assertTrue(inits, "no `terraform init` found in the workflows")
        for name, line in inits:
            self.assertIn("-lockfile=readonly", line, f"{name}: `{line}`")
            self.assertNotIn("-upgrade", line, f"{name}: `{line}`")

    def test_terraform_is_installed_from_the_committed_checksums(self) -> None:
        for path in workflow_files():
            lines = active_workflow_lines(path)
            if not any(TERRAFORM_INIT_RE.search(line) for line in lines):
                continue
            text = "\n".join(lines)
            self.assertTrue("terraform_SHA256SUMS" in text, f"{path.name} must read terraform_SHA256SUMS")
            self.assertTrue("sha256sum -c" in text, f"{path.name} must verify the Terraform zip with sha256sum -c")


class DependabotTest(unittest.TestCase):
    def test_terraform_ecosystem_is_not_updated(self) -> None:
        for raw in read(DEPENDABOT).splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if line.strip().startswith("#"):
                continue
            self.assertNotRegex(line, r"package-ecosystem:\s*[\"']?terraform[\"']?\s*$", f"dependabot.yml: `{raw.strip()}`")


if __name__ == "__main__":
    unittest.main()
