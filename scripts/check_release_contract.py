from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
ACTION_SHA = re.compile(r"^[0-9a-f]{40}$")
PUBLICATION_MUTATIONS = {
    "GitHub CLI release mutation": re.compile(
        r"\bgh\s+release\s+(?:create|delete|edit|upload)\b"
    ),
    "Git tag creation": re.compile(r"\bgit\s+tag\b"),
    "Git tag push": re.compile(
        r"\bgit\s+push\b[^\n]*(?:refs/tags|--tags\b|\$(?:\{)?(?:TAG|RELEASE_TAG))"
    ),
    "GitHub release/ref API mutation": re.compile(
        r"\bgh\s+api\b"
        r"(?=[^\n]*(?:/releases|/git/(?:refs|tags)))"
        r"(?=[^\n]*(?:--method\s+(?:POST|PUT|PATCH|DELETE)\b|-[XfF]\b))"
        r"[^\n]*"
    ),
    "third-party release action": re.compile(
        r"(?:actions/create-release|softprops/action-gh-release|"
        r"ncipollo/release-action|svenstaro/upload-release-action|"
        r"marvinpinto/action-automatic-releases)@"
    ),
}


def project_version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def package_version() -> str:
    text = (ROOT / "src/agnxiv/__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
    if not match:
        raise ValueError("src/agnxiv/__init__.py is missing __version__")
    return match.group(1)


def workflow_failures() -> list[str]:
    failures: list[str] = []
    for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            stripped = line.strip()
            if not re.match(r"^(?:-\s*)?uses:\s+", stripped):
                continue
            target = stripped.split("uses:", 1)[1].split("#", 1)[0].strip()
            if target.startswith("./"):
                continue
            if "@" not in target:
                failures.append(f"{path.relative_to(ROOT)}:{index + 1}: unversioned action")
                continue
            ref = target.rsplit("@", 1)[1]
            if not ACTION_SHA.fullmatch(ref):
                failures.append(
                    f"{path.relative_to(ROOT)}:{index + 1}: action is not pinned to a commit SHA"
                )
            if target.startswith("actions/checkout@"):
                nearby = "\n".join(lines[index + 1 : index + 7])
                if "persist-credentials: false" not in nearby:
                    failures.append(
                        f"{path.relative_to(ROOT)}:{index + 1}: checkout persists credentials"
                    )
    return failures


def unauthorized_publication_workflow_failures(workflows: Path) -> list[str]:
    """Reject release/tag mutation paths outside the protected release workflow.

    This is a bounded static defense against known publication primitives, not a
    proof that arbitrary workflow code can never mutate GitHub state.
    """
    failures: list[str] = []
    paths = set(workflows.glob("*.yml")) | set(workflows.glob("*.yaml"))
    for path in sorted(paths):
        if path.name == "release.yml":
            continue
        text = path.read_text(encoding="utf-8")
        for label, pattern in PUBLICATION_MUTATIONS.items():
            if pattern.search(text):
                failures.append(f"{path.name}: unauthorized {label}")
    return failures


def publication_gate_failures() -> list[str]:
    workflow = ROOT / ".github/workflows/release.yml"
    verifier = ROOT / "scripts/verify_mainline_release_publication.py"
    if not workflow.is_file():
        return ["mainline release workflow is missing"]
    if not verifier.is_file():
        return ["mainline release publication verifier is missing"]
    text = workflow.read_text(encoding="utf-8")
    required = {
        "protected publication environment": "environment: agnxiv-release",
        "signed review verification": "verify-signed-review-receipt",
        "governance authorization verification": "verify-review-governance-authorization",
        "owner authorization verification": "verify-owner-release-authorization",
        "current candidate authorization assertion":
            'decision["candidate_commit"] == os.environ["GITHUB_SHA"]',
        "draft release creation": "--draft --verify-tag",
        "draft repair upload": 'gh release upload "$TAG" --clobber',
        "release asset API inventory": 'releases/${release_id}/assets',
        "release asset API download": 'releases/assets/${asset_id}',
        "downloaded asset verifier": "verify_mainline_release_publication.py assets",
        "downloaded wheel smoke test": "agnxiv-mainline-download-venv/bin/agnxiv --help",
        "final draft publication": 'gh release edit "$TAG" --draft=false',
    }
    failures = [
        f"mainline release workflow lacks {label}"
        for label, fragment in required.items()
        if fragment not in text
    ]
    chain = text.find("Verify complete review and release-authorization chain")
    first_mutation = min(
        position
        for position in (
            text.find("Create annotated tag"),
            text.find("Create or repair draft GitHub Release"),
        )
        if position >= 0
    )
    if chain < 0 or chain >= first_mutation:
        failures.append("release authorization chain does not precede publication mutation")
    failures.extend(
        unauthorized_publication_workflow_failures(ROOT / ".github/workflows")
    )
    return failures


def release_contract_failures() -> list[str]:
    failures: list[str] = []
    pyproject_version = project_version()
    init_version = package_version()

    if not SEMVER.fullmatch(pyproject_version):
        failures.append(f"project version is not stable SemVer: {pyproject_version}")
    if init_version != pyproject_version:
        failures.append(
            f"version mismatch: pyproject={pyproject_version}, package={init_version}"
        )

    changelog = ROOT / "CHANGELOG.md"
    if not changelog.is_file():
        failures.append("CHANGELOG.md is missing")
    else:
        text = changelog.read_text(encoding="utf-8")
        if f"## [{pyproject_version}]" not in text:
            failures.append(f"CHANGELOG.md has no section for {pyproject_version}")

    notes = ROOT / "docs/releases" / f"v{pyproject_version}.md"
    if not notes.is_file():
        failures.append(f"release notes are missing: {notes.relative_to(ROOT)}")

    dockerfile = ROOT / "Dockerfile.service"
    if not dockerfile.is_file() or "@sha256:" not in dockerfile.read_text(
        encoding="utf-8"
    ).splitlines()[0]:
        failures.append("Dockerfile.service base image is not digest-pinned")

    failures.extend(workflow_failures())
    failures.extend(publication_gate_failures())
    return failures


def main() -> int:
    failures = release_contract_failures()
    if failures:
        print("\n".join(f"- {failure}" for failure in failures), file=sys.stderr)
        return 1
    version = project_version()
    print(f"release contract valid for v{version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
