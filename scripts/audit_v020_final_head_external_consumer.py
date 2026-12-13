from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


EXPECTED_HEAD = "e745c7d4014dbe3af919d9796b9ebc6f368505bc"
EXPECTED_CANDIDATE_ZIP = "072495947ea8ae37c051baec63eb001e722a7d5cc4ef3c00ed8bb0f67f7057c7"
EXPECTED_REVIEW_ZIP = "3b64e5ed442747adf36bafa38a02a1d55056a1bcfe26798cde98b046ce2d7b36"
EXPECTED_REVIEW_BUNDLE = "36f7602d8804ba28c5b5fd910eef40b65982d12ed4ba83526654eca3cfaf259e"
EXPECTED_MANUSCRIPT = "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
EXPECTED_REPOSITORY = "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"

CANDIDATE_NAMES = {
    "agnxiv-0.2.0-py3-none-any.whl",
    "agnxiv-0.2.0.tar.gz",
    "agnxiv-v0.2.0-artifact-parity.json",
    "agnxiv-v0.2.0-candidate-identity.json",
    "agnxiv-v0.2.0-external-audit.json",
    "agnxiv-v0.2.0-release-manifest.json",
}
REVIEW_NAMES = {
    "agnxiv-v0.2.0-review.json",
    "agnxiv-v0.2.0-review-independent-audit.json",
    "agnxiv-v0.2.0-review-bundle.zip",
    "agnxiv-v0.2.0-review-stress.json",
}
BUNDLE_NAMES = CANDIDATE_NAMES - {"agnxiv-v0.2.0-candidate-identity.json"}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_name(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and not name.endswith("/")


def read_outer(path: Path, expected_digest: str, expected_names: set[str]) -> dict[str, bytes]:
    raw = path.read_bytes()
    assert digest(raw) == expected_digest
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert all(safe_name(name) for name in names)
        by_base = {PurePosixPath(name).name: archive.read(name) for name in names}
    assert set(by_base) == expected_names
    return by_base


def load(data: bytes) -> dict[str, Any]:
    value = json.loads(data)
    assert isinstance(value, dict)
    return value


def walk(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def python_sources(wheel: bytes, sdist: bytes) -> tuple[dict[str, bytes], dict[str, bytes]]:
    from io import BytesIO

    with zipfile.ZipFile(BytesIO(wheel)) as archive:
        wheel_sources = {
            name: archive.read(name)
            for name in archive.namelist()
            if name.startswith("agnxiv/") and name.endswith(".py")
        }
    with tarfile.open(fileobj=BytesIO(sdist), mode="r:gz") as archive:
        sdist_sources = {}
        for member in archive.getmembers():
            marker = "/src/agnxiv/"
            if member.isfile() and marker in member.name and member.name.endswith(".py"):
                logical = "agnxiv/" + member.name.split(marker, 1)[1]
                extracted = archive.extractfile(member)
                assert extracted is not None
                sdist_sources[logical] = extracted.read()
    return wheel_sources, sdist_sources


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    candidate = read_outer(args.candidate, EXPECTED_CANDIDATE_ZIP, CANDIDATE_NAMES)
    review = read_outer(args.review, EXPECTED_REVIEW_ZIP, REVIEW_NAMES)

    identity = load(candidate["agnxiv-v0.2.0-candidate-identity.json"])
    assert identity == {
        "candidate_commit": EXPECTED_HEAD,
        "checked_out_commit": EXPECTED_HEAD,
        "event_name": "pull_request",
        "github_sha": "dc9924b4a1ebbaf4b6b871132c96c6c51ec0f42d",
        "passed": True,
        "pull_request_head_sha": EXPECTED_HEAD,
        "schema": "agnxiv.release-candidate-identity/1",
        "source": "pull_request.head.sha",
    }

    manifest = load(candidate["agnxiv-v0.2.0-release-manifest.json"])
    assert manifest["schema"] == "agnxiv.release-candidate/1"
    assert manifest["version"] == "0.2.0"
    assert manifest["commit"] == EXPECTED_HEAD
    assert manifest["published_release"] is False
    assert manifest["acceptance"] == {
        "clean_wheel_install": True,
        "dependency_check": True,
        "doctor_ready": True,
        "false_pass": False,
        "final_verdict": "UNABLE_TO_VERIFY",
        "pinned_external_workflow_completed": True,
        "source_to_wheel_byte_identity": True,
    }
    artifacts = {item["name"]: item for item in manifest["artifacts"]}
    for name, item in artifacts.items():
        assert len(candidate[name]) == item["size"]
        assert digest(candidate[name]) == item["sha256"]

    parity = load(candidate["agnxiv-v0.2.0-artifact-parity.json"])
    assert parity["schema"] == "agnxiv.artifact-parity/1"
    assert parity["commit"] == EXPECTED_HEAD
    assert parity["version"] == "0.2.0"
    assert parity["passed"] is True and parity["byte_identical"] is True
    wheel = candidate["agnxiv-0.2.0-py3-none-any.whl"]
    sdist = candidate["agnxiv-0.2.0.tar.gz"]
    assert digest(wheel) == parity["checkout_wheel"]["sha256"]
    assert digest(sdist) == parity["sdist"]["sha256"]
    wheel_sources, sdist_sources = python_sources(wheel, sdist)
    assert wheel_sources == sdist_sources
    assert len(wheel_sources) == 43

    external = load(candidate["agnxiv-v0.2.0-external-audit.json"])
    objects = list(walk(external))
    assert external["schema"] == "agnxiv.external-run/1"
    assert external["status"] == "needs_review" and external["error"] is None
    assert any(
        item.get("arxiv_id") == "2604.15702v2"
        and item.get("sha256") == EXPECTED_MANUSCRIPT
        and item.get("identity_verified") is True
        for item in objects
    )
    assert any(
        isinstance(item.get("git"), dict)
        and item["git"].get("commit") == EXPECTED_REPOSITORY
        and item["git"].get("dirty") is False
        for item in objects
    )
    executions = [item["execution"] for item in objects if isinstance(item.get("execution"), dict)]
    assert any(
        item.get("returncode") == 0
        and item.get("source_unchanged") is True
        and item.get("artifacts_unchanged") is True
        for item in executions
    )
    assert any(item.get("observation_method") == "explicit_regex" for item in objects)
    assert any(item.get("provisional_verdict") == "CONTRADICTED" for item in objects)
    records = [item["record"] for item in objects if isinstance(item.get("record"), dict)]
    observed = {(item.get("expected"), item.get("observed_mean"), item.get("verdict")) for item in records}
    assert (0.51, 0.504, "UNABLE_TO_VERIFY") in observed
    assert (0.68, 0.67, "UNABLE_TO_VERIFY") in observed
    assert all("comparison violated" in item.get("rationale", "") for item in records)

    bundle = review["agnxiv-v0.2.0-review-bundle.zip"]
    assert digest(bundle) == EXPECTED_REVIEW_BUNDLE
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        assert set(archive.namelist()) == BUNDLE_NAMES
        assert all(archive.read(name) == candidate[name] for name in BUNDLE_NAMES)

    review_result = load(review["agnxiv-v0.2.0-review.json"])
    independent = load(review["agnxiv-v0.2.0-review-independent-audit.json"])
    stress = load(review["agnxiv-v0.2.0-review-stress.json"])
    assert review_result["accepted"] is True and review_result["false_pass"] is False
    assert review_result["expected_commit"] == EXPECTED_HEAD
    assert review_result["final_verdict"] == "UNABLE_TO_VERIFY"
    assert independent["passed"] is True and independent["candidate_commit"] == EXPECTED_HEAD
    assert stress["overall_passed"] is True
    assert stress["attack_cases"] == 192 and stress["attack_false_passes"] == 0
    assert stress["accepted_controls"] == stress["valid_controls"] == 32

    pip_check = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert pip_check.returncode == 0, pip_check.stdout + pip_check.stderr
    cli = Path(sys.executable).parent / "agnxiv"
    help_run = subprocess.run(
        [str(cli), "--help"], check=False, capture_output=True, text=True
    )
    assert help_run.returncode == 0, help_run.stdout + help_run.stderr
    doctor_run = subprocess.run(
        [str(cli), "doctor"], check=False, capture_output=True, text=True
    )
    assert doctor_run.returncode == 2, doctor_run.stdout + doctor_run.stderr
    doctor = json.loads(doctor_run.stdout)
    assert doctor["schema"] == "agnxiv.readiness/1" and doctor["ready"] is False
    assert doctor["checks"]["git"]["ready"] is True
    assert doctor["checks"]["docker_cli"]["ready"] is False
    assert doctor["checks"]["pdf_support"]["ready"] is False
    help_text = help_run.stdout
    assert "verify-external" in help_text and "doctor" in help_text
    assert importlib.metadata.version("agnxiv") == "0.2.0"
    entry_points = importlib.metadata.entry_points(group="console_scripts")
    assert any(item.name == "agnxiv" and item.value == "agnxiv.cli:app" for item in entry_points)

    result = {
        "schema": "agnxiv.final-head-external-consumer-audit/1",
        "status": "passed",
        "candidate_commit": EXPECTED_HEAD,
        "candidate_artifact_id": 15665703926,
        "candidate_zip_sha256": EXPECTED_CANDIDATE_ZIP,
        "review_artifact_id": 15667337936,
        "review_zip_sha256": EXPECTED_REVIEW_ZIP,
        "review_bundle_sha256": EXPECTED_REVIEW_BUNDLE,
        "wheel_sha256": digest(wheel),
        "sdist_sha256": digest(sdist),
        "wheel_sdist_python_modules": len(wheel_sources),
        "wheel_sdist_python_bytes_equal": True,
        "installed_distribution_version": importlib.metadata.version("agnxiv"),
        "pip_check": "passed",
        "cli_help": "passed",
        "doctor_fail_closed_without_docker_pdf": True,
        "external_identity": {
            "arxiv_id": "2604.15702v2",
            "manuscript_sha256": EXPECTED_MANUSCRIPT,
            "repository_commit": EXPECTED_REPOSITORY,
        },
        "reproduced_observations": [
            {"expected": 0.51, "observed": 0.504, "final_verdict": "UNABLE_TO_VERIFY"},
            {"expected": 0.68, "observed": 0.67, "final_verdict": "UNABLE_TO_VERIFY"},
        ],
        "stress": {"attacks": 192, "false_passes": 0, "controls": 32, "false_rejects": 0},
        "published_release": False,
        "limitations": [
            "The independent consumer environment did not provide Docker or the PDF extra.",
            "The hosted audit, not this consumer environment, executed the external repository.",
            "No merge, tag, registry publication, public release, or deployment was performed.",
        ],
    }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
