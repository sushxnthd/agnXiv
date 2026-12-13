from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
import zipfile
from collections.abc import Iterable
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any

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
MANIFEST_ARTIFACT_NAMES = BUNDLE_NAMES - {"agnxiv-v0.2.0-release-manifest.json"}


class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_name(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        bool(name)
        and not path.is_absolute()
        and ".." not in path.parts
        and not name.endswith("/")
    )


def load(data: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuditError(f"{label}: invalid JSON") from exc
    require(isinstance(value, dict), f"{label}: root must be an object")
    return value


def read_outer(
    path: Path, expected_names: set[str], label: str
) -> tuple[bytes, dict[str, bytes]]:
    raw = path.read_bytes()
    try:
        with zipfile.ZipFile(BytesIO(raw)) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)), f"{label}: duplicate member path")
            require(
                all(safe_name(name) for name in names), f"{label}: unsafe member path"
            )
            bases = [PurePosixPath(name).name for name in names]
            require(
                len(bases) == len(set(bases)), f"{label}: duplicate member basename"
            )
            members = {PurePosixPath(name).name: archive.read(name) for name in names}
    except zipfile.BadZipFile as exc:
        raise AuditError(f"{label}: invalid ZIP") from exc
    require(set(members) == expected_names, f"{label}: unexpected member set")
    return raw, members


def walk(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def python_sources(
    wheel: bytes, sdist: bytes
) -> tuple[dict[str, bytes], dict[str, bytes]]:
    try:
        with zipfile.ZipFile(BytesIO(wheel)) as archive:
            wheel_sources = {
                name: archive.read(name)
                for name in archive.namelist()
                if name.startswith("agnxiv/") and name.endswith(".py")
            }
        with tarfile.open(fileobj=BytesIO(sdist), mode="r:gz") as archive:
            sdist_sources: dict[str, bytes] = {}
            for member in archive.getmembers():
                marker = "/src/agnxiv/"
                if (
                    member.isfile()
                    and marker in member.name
                    and member.name.endswith(".py")
                ):
                    logical = "agnxiv/" + member.name.split(marker, 1)[1]
                    extracted = archive.extractfile(member)
                    require(
                        extracted is not None, f"sdist: cannot extract {member.name}"
                    )
                    sdist_sources[logical] = extracted.read()
    except (zipfile.BadZipFile, tarfile.TarError) as exc:
        raise AuditError("distribution archive is invalid") from exc
    return wheel_sources, sdist_sources


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fail-closed current-head agnXiv byte audit"
    )
    parser.add_argument("candidate", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--candidate-artifact-id", type=int, required=True)
    parser.add_argument("--review-artifact-id", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    candidate_raw, candidate = read_outer(args.candidate, CANDIDATE_NAMES, "candidate")
    review_raw, review = read_outer(args.review, REVIEW_NAMES, "review")

    identity = load(candidate["agnxiv-v0.2.0-candidate-identity.json"], "identity")
    require(
        identity.get("schema") == "agnxiv.release-candidate-identity/1",
        "identity: schema",
    )
    require(identity.get("passed") is True, "identity: not passed")
    for field in ("candidate_commit", "checked_out_commit", "pull_request_head_sha"):
        require(
            identity.get(field) == args.expected_head, f"identity: {field} mismatch"
        )

    manifest = load(candidate["agnxiv-v0.2.0-release-manifest.json"], "manifest")
    require(manifest.get("schema") == "agnxiv.release-candidate/1", "manifest: schema")
    require(manifest.get("version") == "0.2.0", "manifest: version")
    require(manifest.get("commit") == args.expected_head, "manifest: commit")
    require(manifest.get("published_release") is False, "manifest: publication claim")
    acceptance = manifest.get("acceptance")
    require(isinstance(acceptance, dict), "manifest: missing acceptance")
    require(acceptance.get("false_pass") is False, "manifest: false pass")
    require(
        acceptance.get("final_verdict") == "UNABLE_TO_VERIFY",
        "manifest: unsafe verdict",
    )
    require(
        acceptance.get("source_to_wheel_byte_identity") is True,
        "manifest: source parity",
    )
    artifact_rows = manifest.get("artifacts")
    require(isinstance(artifact_rows, list), "manifest: artifacts must be a list")
    artifacts = {
        item.get("name"): item for item in artifact_rows if isinstance(item, dict)
    }
    for name in MANIFEST_ARTIFACT_NAMES:
        item = artifacts.get(name)
        require(isinstance(item, dict), f"manifest: missing {name}")
        require(
            item.get("size") == len(candidate[name]),
            f"manifest: size mismatch for {name}",
        )
        require(
            item.get("sha256") == digest(candidate[name]),
            f"manifest: digest mismatch for {name}",
        )

    parity = load(candidate["agnxiv-v0.2.0-artifact-parity.json"], "parity")
    require(parity.get("schema") == "agnxiv.artifact-parity/1", "parity: schema")
    require(parity.get("commit") == args.expected_head, "parity: commit")
    require(
        parity.get("passed") is True and parity.get("byte_identical") is True,
        "parity: failed",
    )
    wheel = candidate["agnxiv-0.2.0-py3-none-any.whl"]
    sdist = candidate["agnxiv-0.2.0.tar.gz"]
    wheel_sources, sdist_sources = python_sources(wheel, sdist)
    require(bool(wheel_sources), "distribution: no Python modules")
    require(
        wheel_sources == sdist_sources, "distribution: wheel/sdist Python bytes differ"
    )

    external = load(candidate["agnxiv-v0.2.0-external-audit.json"], "external audit")
    objects = list(walk(external))
    require(external.get("schema") == "agnxiv.external-run/1", "external audit: schema")
    require(
        external.get("status") == "needs_review" and external.get("error") is None,
        "external audit: status",
    )
    require(
        any(
            item.get("arxiv_id") == "2604.15702v2"
            and item.get("sha256") == EXPECTED_MANUSCRIPT
            and item.get("identity_verified") is True
            for item in objects
        ),
        "external audit: manuscript identity",
    )
    require(
        any(
            isinstance(item.get("git"), dict)
            and item["git"].get("commit") == EXPECTED_REPOSITORY
            and item["git"].get("dirty") is False
            for item in objects
        ),
        "external audit: repository identity",
    )
    records = [
        item["record"] for item in objects if isinstance(item.get("record"), dict)
    ]
    observed = {
        (item.get("expected"), item.get("observed_mean"), item.get("verdict"))
        for item in records
    }
    require(
        (0.51, 0.504, "UNABLE_TO_VERIFY") in observed,
        "external audit: first abstention",
    )
    require(
        (0.68, 0.67, "UNABLE_TO_VERIFY") in observed,
        "external audit: second abstention",
    )

    bundle = review["agnxiv-v0.2.0-review-bundle.zip"]
    try:
        with zipfile.ZipFile(BytesIO(bundle)) as archive:
            names = archive.namelist()
            require(set(names) == BUNDLE_NAMES, "review bundle: member set")
            require(
                all(archive.read(name) == candidate[name] for name in names),
                "review bundle: byte mismatch",
            )
    except zipfile.BadZipFile as exc:
        raise AuditError("review bundle: invalid ZIP") from exc

    review_result = load(review["agnxiv-v0.2.0-review.json"], "review result")
    independent = load(
        review["agnxiv-v0.2.0-review-independent-audit.json"], "independent audit"
    )
    stress = load(review["agnxiv-v0.2.0-review-stress.json"], "stress result")
    require(review_result.get("accepted") is True, "review: not accepted")
    require(review_result.get("false_pass") is False, "review: false pass")
    require(
        review_result.get("expected_commit") == args.expected_head, "review: commit"
    )
    require(
        review_result.get("final_verdict") == "UNABLE_TO_VERIFY",
        "review: unsafe verdict",
    )
    require(
        independent.get("passed") is True
        and independent.get("candidate_commit") == args.expected_head,
        "independent audit: failed",
    )
    require(stress.get("overall_passed") is True, "stress: failed")
    require(
        stress.get("attack_cases") == 192 and stress.get("attack_false_passes") == 0,
        "stress: false-pass boundary",
    )
    require(
        stress.get("accepted_controls") == stress.get("valid_controls") == 32,
        "stress: control rejection",
    )

    result = {
        "schema": "agnxiv.current-head-byte-audit/1",
        "status": "passed",
        "candidate_commit": args.expected_head,
        "candidate_artifact_id": args.candidate_artifact_id,
        "candidate_zip_sha256": digest(candidate_raw),
        "review_artifact_id": args.review_artifact_id,
        "review_zip_sha256": digest(review_raw),
        "review_bundle_sha256": digest(bundle),
        "wheel_sha256": digest(wheel),
        "sdist_sha256": digest(sdist),
        "wheel_sdist_python_modules": len(wheel_sources),
        "wheel_sdist_python_bytes_equal": True,
        "external_identity": {
            "arxiv_id": "2604.15702v2",
            "manuscript_sha256": EXPECTED_MANUSCRIPT,
            "repository_commit": EXPECTED_REPOSITORY,
        },
        "reproduced_observations": [
            {"expected": 0.51, "observed": 0.504, "final_verdict": "UNABLE_TO_VERIFY"},
            {"expected": 0.68, "observed": 0.67, "final_verdict": "UNABLE_TO_VERIFY"},
        ],
        "stress": {
            "attacks": 192,
            "false_passes": 0,
            "controls": 32,
            "false_rejects": 0,
        },
        "published_release": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except AuditError as exc:
        print(
            json.dumps(
                {
                    "schema": "agnxiv.current-head-byte-audit/1",
                    "status": "failed",
                    "error": str(exc),
                },
                sort_keys=True,
            ),
            file=__import__("sys").stderr,
        )
        raise SystemExit(1) from None
