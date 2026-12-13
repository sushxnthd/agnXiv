from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from agnxiv.build import EnvironmentBuildError, build_python_environment, plan_python_environment
from agnxiv.environment import infer_python_environment

SCICOQA_COMMIT = "463162906459be508ed4a2294fcaede9fa072036"
_MIN_CLASSIFICATION_CASES = 20
_MIN_CLASSIFICATION_ACCURACY = 0.95
_MIN_BUILD_ATTEMPTS = 8
_MIN_BUILD_SUCCESS_RATE = 0.75
_BUILD_TIMEOUT_SECONDS = 600

_VERSIONED_GITHUB_RE = re.compile(
    r"^https://github\.com/(?P<slug>[^/]+/[^/]+)/tree/(?P<commit>[0-9a-fA-F]{40})/?$"
)
_PYTHON_VERSION_RE = re.compile(r"\bpython(?:\s*=?\s*)?(3\.\d+)", flags=re.IGNORECASE)
_OBVIOUS_STDLIB_REQUIREMENTS = {"ast", "csv", "re", "unicodedata"}
_REQUIREMENT_ALIASES = {"dateutil": "python-dateutil"}
_SUPPORTED_PYTHON_MINORS = ("3.6", "3.7", "3.8", "3.9", "3.10", "3.11", "3.12")
_PYTHON_IMAGE_DIGESTS = {
    "3.6": "sha256:2cfebc27956e6a55f78606864d91fe527696f9e32a724e6f9702b5f9602d0474",
    "3.7": "sha256:b53f496ca43e5af6994f8e316cf03af31050bf7944e0e4a308ad86c001cf028b",
    "3.8": "sha256:1d52838af602b4b5a831beb13a0e4d073280665ea7be7f69ce2382f29c5a613f",
    "3.9": "sha256:2d97f6910b16bd338d3060f261f53f144965f755599aab1acda1e13cf1731b1b",
    "3.10": "sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d",
    "3.11": "sha256:e88e9763f943ec1834f992a4b51e0f24500486803e8bc534e5767af9ea65f6ce",
    "3.12": "sha256:a6e34c598f2467ed0e9a8d349809fcd8b5c603269512df273a0bb1784edc11b1",
}


def _stable_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _load_exclusions(path: Path | None) -> set[str]:
    if path is None:
        return set()
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }


def _load_rows(paths: list[Path]) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    for path in paths:
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            row = json.loads(raw)
            versioned = str(row.get("code_url_versioned") or "").strip()
            match = _VERSIONED_GITHUB_RE.match(versioned)
            if not match:
                continue
            key = f"{match.group('slug')}@{match.group('commit').lower()}"
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                {
                    "key": key,
                    "slug": match.group("slug"),
                    "commit": match.group("commit").lower(),
                    "paper": row.get("paper_url_versioned") or row.get("paper_url"),
                    "origin_type": row.get("origin_type"),
                }
            )
    return rows


def _clone(slug: str, commit: str, destination: Path) -> None:
    subprocess.run(
        ["git", "init", "-q", str(destination)],
        check=True,
        timeout=30,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(destination),
            "remote",
            "add",
            "origin",
            f"https://github.com/{slug}.git",
        ],
        check=True,
        timeout=30,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(destination),
            "fetch",
            "--depth",
            "1",
            "--filter=blob:none",
            "origin",
            commit,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=120,
    )
    subprocess.run(
        ["git", "-C", str(destination), "checkout", "-q", "--detach", "FETCH_HEAD"],
        check=True,
        timeout=30,
    )


def _ground_truth_source(root: Path) -> str | None:
    if (root / "uv.lock").is_file() or (root / "poetry.lock").is_file():
        return "lockfile"
    if any(
        (root / name).is_file()
        for name in (
            "requirements.txt",
            "pyproject.toml",
            "setup.py",
            "setup.cfg",
            "environment.yml",
            "environment.yaml",
        )
    ):
        return "manifest"
    if any(path.is_file() for path in root.rglob("*.py")):
        return "import_scan"
    return None


def _small_safe_requirements(root: Path) -> bool:
    path = root / "requirements.txt"
    if not path.is_file() or path.is_symlink():
        return False
    active = [
        line.strip()
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not active or len(active) > 20:
        return False
    try:
        plan = plan_python_environment(
            root,
            base_image=f"python@{_PYTHON_IMAGE_DIGESTS['3.11']}",
        )
    except (OSError, UnicodeError, ValueError):
        return False
    return plan.safe_manifest_only


def _historical_python_images(root: Path) -> list[str]:
    readme = ""
    for name in ("README.md", "README.rst", "README.txt"):
        path = root / name
        if path.is_file() and not path.is_symlink():
            readme = path.read_text(encoding="utf-8", errors="ignore")
            break

    explicit: list[str] = []
    for match in _PYTHON_VERSION_RE.finditer(readme):
        version = match.group(1)
        if version == "3.5":
            version = "3.6"
        if version in _SUPPORTED_PYTHON_MINORS and version not in explicit:
            explicit.append(version)

    fallback = ["3.7", "3.6", "3.9", "3.8", "3.10", "3.11", "3.12"]
    ordered = explicit + [version for version in fallback if version not in explicit]
    return [f"python@{_PYTHON_IMAGE_DIGESTS[version]}" for version in ordered]


def _repair_historical_requirements(root: Path, destination: Path) -> list[str]:
    source = root / "requirements.txt"
    repairs: list[str] = []
    rendered: list[str] = []

    for raw in source.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = raw.strip()
        lowered = stripped.lower()

        if lowered in _OBVIOUS_STDLIB_REQUIREMENTS:
            repairs.append(f"dropped stdlib requirement: {stripped}")
            continue
        alias = _REQUIREMENT_ALIASES.get(lowered)
        if alias is not None:
            rendered.append(alias)
            repairs.append(f"normalized requirement alias: {stripped} -> {alias}")
            continue
        rendered.append(raw)

    destination.mkdir(parents=True, exist_ok=True)
    (destination / "requirements.txt").write_text(
        "\n".join(rendered).rstrip() + "\n",
        encoding="utf-8",
    )
    return repairs


def _attempt_build(root: Path) -> tuple[bool, str | None, str | None]:
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="agnxiv-env-repair-") as temp:
        build_root = Path(temp)
        repairs = _repair_historical_requirements(root, build_root)

        for image in _historical_python_images(root):
            try:
                result = build_python_environment(
                    build_root,
                    base_image=image,
                    timeout_seconds=_BUILD_TIMEOUT_SECONDS,
                )
            except EnvironmentBuildError as exc:
                errors.append(f"{image}: {str(exc)[-700:]}")
                continue

            detail = result.plan.dependency_precision
            if repairs:
                detail += "; " + "; ".join(repairs)
            return True, image, detail

    return False, None, " | ".join(errors)[-4000:]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", action="append", required=True)
    parser.add_argument("--exclude")
    parser.add_argument("--max-classification", type=int, default=30)
    parser.add_argument("--max-builds", type=int, default=8)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    exclusions = _load_exclusions(Path(args.exclude) if args.exclude else None)
    candidates = [
        row
        for row in _load_rows([Path(value) for value in args.input])
        if row["key"] not in exclusions
    ]
    candidates.sort(key=lambda row: _stable_key(row["key"] + "|agnxiv-env-heldout-v1"))

    classification_rows: list[dict] = []
    build_rows: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="agnxiv-env-validation-") as temp:
        base = Path(temp)
        for row in candidates:
            classified_count = sum(
                item.get("status") == "classified" for item in classification_rows
            )
            if classified_count >= args.max_classification and len(build_rows) >= args.max_builds:
                break

            checkout = base / hashlib.sha256(row["key"].encode()).hexdigest()[:16]
            try:
                _clone(row["slug"], row["commit"], checkout)
            except (subprocess.SubprocessError, OSError) as exc:
                classification_rows.append(
                    {
                        **row,
                        "status": "clone_failed",
                        "matched": False,
                        "error": str(exc),
                    }
                )
                shutil.rmtree(checkout, ignore_errors=True)
                continue

            expected = _ground_truth_source(checkout)
            if expected is None:
                shutil.rmtree(checkout, ignore_errors=True)
                continue

            inferred = infer_python_environment(checkout)
            matched = inferred.dependency_source == expected
            classification_rows.append(
                {
                    **row,
                    "status": "classified",
                    "expected_dependency_source": expected,
                    "inferred_dependency_source": inferred.dependency_source,
                    "dependency_precision": inferred.dependency_precision,
                    "historical_fidelity": inferred.historical_fidelity,
                    "matched": matched,
                }
            )

            if len(build_rows) < args.max_builds and _small_safe_requirements(checkout):
                success, image, detail = _attempt_build(checkout)
                build_rows.append(
                    {
                        **row,
                        "success": success,
                        "base_image": image,
                        "detail": detail,
                    }
                )

            shutil.rmtree(checkout, ignore_errors=True)

            classified_count = sum(
                item.get("status") == "classified" for item in classification_rows
            )
            if classified_count >= args.max_classification and len(build_rows) >= args.max_builds:
                break

    classified = [row for row in classification_rows if row.get("status") == "classified"]
    classification_accuracy = (
        sum(bool(row["matched"]) for row in classified) / len(classified) if classified else 0.0
    )
    build_successes = sum(bool(row["success"]) for row in build_rows)
    build_success_rate = build_successes / len(build_rows) if build_rows else 0.0

    passed = (
        len(classified) >= _MIN_CLASSIFICATION_CASES
        and classification_accuracy >= _MIN_CLASSIFICATION_ACCURACY
        and len(build_rows) >= _MIN_BUILD_ATTEMPTS
        and build_success_rate >= _MIN_BUILD_SUCCESS_RATE
    )

    report = {
        "schema_version": "agnxiv.historical-environment-validation/2",
        "evaluation_role": "heldout_external_historical_environment",
        "source": {
            "dataset": "SciCoQA v1.1",
            "repository": "UKPLab/scicoqa",
            "commit": SCICOQA_COMMIT,
            "sampling_seed": "agnxiv-env-heldout-v1",
        },
        "scope": (
            "Pinned historical research repositories are cloned at their SciCoQA "
            "commit. AgnXiv must recover the dependency-source class correctly, "
            "then successfully construct a dependency-only Docker environment for "
            "a deterministic subset with small safe requirements manifests."
        ),
        "thresholds": {
            "minimum_classification_cases": _MIN_CLASSIFICATION_CASES,
            "minimum_classification_accuracy": _MIN_CLASSIFICATION_ACCURACY,
            "minimum_build_attempts": _MIN_BUILD_ATTEMPTS,
            "minimum_build_success_rate": _MIN_BUILD_SUCCESS_RATE,
        },
        "runtime_images": {
            version: f"python@{digest}" for version, digest in _PYTHON_IMAGE_DIGESTS.items()
        },
        "environment_build_timeout_seconds": _BUILD_TIMEOUT_SECONDS,
        "candidate_repositories": len(candidates),
        "excluded_development_repositories": len(exclusions),
        "classification_cases": len(classified),
        "classification_accuracy": classification_accuracy,
        "build_attempts": len(build_rows),
        "build_successes": build_successes,
        "build_success_rate": build_success_rate,
        "passed": passed,
        "classification_results": classification_rows,
        "build_results": build_rows,
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))

    if not passed:
        raise SystemExit(
            "historical environment gate failed: "
            f"classification={len(classified)} @ {classification_accuracy:.3f}, "
            f"builds={build_successes}/{len(build_rows)}"
        )


if __name__ == "__main__":
    main()
