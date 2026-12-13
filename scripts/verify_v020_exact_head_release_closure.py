from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


CANDIDATE = "aa57bc4c4aa05ee2c0c7433c55c1ed648c94fbc3"
WORKFLOWS = {
    "CLI real-paper acceptance",
    "deepwalk-auto",
    "evidence-integrity",
    "external-benchmark",
    "external-security-review",
    "generate-service-lock",
    "ops-slo-monitor",
    "production-gate",
    "release",
    "research-diagnostic",
    "sandbox-boundary",
    "scientific-validation",
    "security-audit",
    "service-image",
    "test",
    "v0.2.0 release candidate",
    "zero-manifest-real-paper",
}
ARTIFACTS = {
    "agnxiv-v0.2.0-release-candidate": (
        16632315150,
        "9b0e344a49c135c689bc4ff6782ccd48ecb3abe8a1e9e81402238c876db5f613",
    ),
    "agnxiv-v0.2.0-independent-review": (
        16631991037,
        "59509f03c38257c9d33f95764bdc4c86cc94bd44de9b94f13e594a43cdd7dec7",
    ),
    "agnxiv-v0.2.0-offline-wheelhouse": (
        16631314204,
        "92044b7cbfe933dfad8249a106fca8a585e3bdc06dbf166ca4bfff8e263c3010",
    ),
}
PUBLICATION_BLOCKERS = [
    "independent_human_security_review_pending",
    "real_governance_authorization_pending",
    "real_owner_release_authorization_pending",
]


class ClosureError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ClosureError(message)


def is_hash(value: object, length: int = 64) -> bool:
    return isinstance(value, str) and re.fullmatch(
        rf"[0-9a-f]{{{length}}}", value
    ) is not None


def verify(payload: dict[str, Any]) -> dict[str, Any]:
    require(
        payload.get("schema") == "agnxiv.exact-head-release-closure/1",
        "schema mismatch",
    )
    require(payload.get("version") == "0.2.0", "version mismatch")
    require(payload.get("candidate_commit") == CANDIDATE, "candidate mismatch")
    require(
        payload.get("branch") == "hardening/scoped-environment-recovery",
        "branch mismatch",
    )

    pr = payload.get("pull_request")
    require(isinstance(pr, dict), "pull request missing")
    require(
        pr == {"number": 50, "state": "open", "draft": True, "merged": False},
        "pull request is not open, draft, and unmerged",
    )
    require(
        payload.get("tag") == {"name": "v0.2.0", "state": "absent"},
        "public tag is present or malformed",
    )

    lineage = payload.get("security_lineage")
    require(isinstance(lineage, list) and len(lineage) == 3, "lineage missing")
    require(
        {item.get("commit") for item in lineage}
        == {
            "446d8b750ca2d6d5a9aed715d99e1c3a854caee1",
            "312e82dbc49c812338e5122b56fd693586f0cac8",
            "318c244344a1be3e5c713c3d8f4112e1c716eac9",
        },
        "security lineage mismatch",
    )
    require(all(item.get("is_ancestor") is True for item in lineage), "lineage unproved")

    workflows = payload.get("workflows")
    require(isinstance(workflows, list), "workflow list missing")
    require(len(workflows) == len(WORKFLOWS), "workflow count mismatch")
    require(
        {item.get("name") for item in workflows} == WORKFLOWS,
        "workflow set mismatch",
    )
    require(
        len({item.get("id") for item in workflows}) == len(WORKFLOWS),
        "workflow IDs are not unique",
    )
    for item in workflows:
        require(item.get("status") == "completed", "workflow incomplete")
        require(item.get("conclusion") == "success", "workflow failed")
        require(item.get("head") == CANDIDATE, "workflow head mismatch")
        require(isinstance(item.get("id"), int) and item["id"] > 0, "bad workflow ID")

    artifacts = payload.get("artifacts")
    require(isinstance(artifacts, list), "artifact list missing")
    require(len(artifacts) == len(ARTIFACTS), "artifact count mismatch")
    by_name = {item.get("name"): item for item in artifacts}
    require(set(by_name) == set(ARTIFACTS), "artifact set mismatch")
    for name, (artifact_id, digest) in ARTIFACTS.items():
        item = by_name[name]
        require(item.get("id") == artifact_id, "artifact ID mismatch")
        require(item.get("github_sha256") == digest, "GitHub digest mismatch")
        require(item.get("downloaded_sha256") == digest, "downloaded digest mismatch")
        require(item.get("head") == CANDIDATE, "artifact head mismatch")
        require(item.get("expired") is False, "artifact expired")

    review = payload.get("fresh_review_bundle")
    require(isinstance(review, dict), "fresh review missing")
    require(review.get("candidate_commit") == CANDIDATE, "review commit mismatch")
    require(is_hash(review.get("bundle_sha256")), "bundle digest missing")
    require(is_hash(review.get("primary_result_sha256")), "primary digest missing")
    require(is_hash(review.get("independent_result_sha256")), "audit digest missing")
    require(is_hash(review.get("stress_result_sha256")), "stress digest missing")
    require(review.get("primary_accepted") is True, "primary review rejected")
    require(review.get("independent_passed") is True, "independent review failed")
    require(review.get("wheel_python_modules") == 44, "wheel module count mismatch")
    require(review.get("sdist_python_modules") == 44, "sdist module count mismatch")
    require(review.get("final_verdict") == "UNABLE_TO_VERIFY", "unsafe final verdict")
    require(review.get("false_pass") is False, "false pass recorded")
    require(
        review.get("stress_attacks") == 192
        and review.get("stress_false_passes") == 0
        and review.get("valid_controls") == 32,
        "review stress matrix mismatch",
    )

    offline = payload.get("offline_wheelhouse")
    require(isinstance(offline, dict), "offline wheelhouse missing")
    require(offline.get("candidate_commit") == CANDIDATE, "wheelhouse commit mismatch")
    for key in (
        "archive_sha256",
        "inner_archive_sha256",
        "manifest_sha256",
        "hosted_install_result_sha256",
        "hosted_stress_result_sha256",
    ):
        require(is_hash(offline.get(key)), f"{key} missing")
    require(offline.get("version") == "0.2.0", "wheelhouse version mismatch")
    require(offline.get("network_index_disabled") is True, "network index was enabled")
    require(offline.get("hosted_install_success") is True, "offline install failed")
    require(offline.get("pip_check_passed") is True, "dependency check failed")
    require(offline.get("doctor_ready") is True, "hosted runtime not ready")
    require(
        offline.get("target")
        == {
            "implementation": "CPython",
            "python": "3.11",
            "system": "Linux",
            "machine": "x86_64",
        },
        "wheelhouse target mismatch",
    )
    require(
        offline.get("fresh_byte_verification") == "passed",
        "fresh wheelhouse verification failed",
    )
    require(
        offline.get("local_install_replay")
        == {
            "status": "not_applicable",
            "reason": "review_runner_python_3.12_not_frozen_cpython_3.11_target",
        },
        "local replay boundary mismatch",
    )

    gates = payload.get("publication_gates")
    require(isinstance(gates, dict), "publication gates missing")
    require(gates.get("independent_human_security_review") == "pending", "review status changed")
    require(gates.get("real_governance_authorization") == "pending", "governance status changed")
    require(gates.get("real_owner_release_authorization") == "pending", "owner status changed")

    result = {
        "schema": "agnxiv.exact-head-release-closure-decision/1",
        "candidate_commit": CANDIDATE,
        "machine_release_ready": True,
        "release_authorized": False,
        "workflow_successes": len(workflows),
        "artifact_bytes_verified": len(artifacts),
        "review_attack_false_passes": review["stress_false_passes"],
        "final_scientific_verdict": review["final_verdict"],
        "publication_blockers": PUBLICATION_BLOCKERS,
        "tag_present": False,
    }
    expected = payload.get("expected_decision")
    if expected is not None:
        for key, value in expected.items():
            require(result.get(key) == value, f"expected {key} mismatch")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
