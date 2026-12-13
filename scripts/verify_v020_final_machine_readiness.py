#!/usr/bin/env python3
"""Verify the frozen agnXiv v0.2.0 final machine-readiness packet."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


CANDIDATE = "3434886677cdace262a0ebbc84a4adf85b942bbf"
PROTOCOL = "f9080fa32d74f4dda9c839319a544f1f4a8feda9"
WORKFLOWS = {
    "CLI real-paper acceptance": 47186111476,
    "deepwalk-auto": 47186111286,
    "evidence-integrity": 47186111229,
    "external-benchmark": 47186111273,
    "external-security-review": 47186111615,
    "generate-service-lock": 47186111256,
    "ops-slo-monitor": 47186111234,
    "production-gate": 47186111283,
    "release": 47186111408,
    "research-diagnostic": 47186111326,
    "sandbox-boundary": 47186111226,
    "scientific-validation": 47186111338,
    "security-audit": 47186111260,
    "service-image": 47186111847,
    "test": 47186111854,
    "v0.2.0 release candidate": 47186111443,
    "zero-manifest-real-paper": 47186111559,
}
ARTIFACTS = {
    "agnxiv-v0.2.0-release-candidate": (
        15766191089,
        "a4b9dfdf86d2f33f184a744f57fafa07e706d1923762fc3c68a09bc58507b782",
    ),
    "agnxiv-v0.2.0-independent-review": (
        15763769298,
        "9baaf9a9262efb66445ecbf980016b5a4daa260cb7a43accd06b90fbc513c429",
    ),
    "agnxiv-v0.2.0-offline-wheelhouse": (
        15764533959,
        "73ddd2aa61bb495188dbb81bb38ac28586f40b78f0cf86f9d8171d80ed980201",
    ),
}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class ReadinessError(ValueError):
    """The frozen packet violates the decision contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ReadinessError(message)


def sha256(value: object) -> bool:
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def verify(payload: dict[str, Any]) -> dict[str, Any]:
    require(payload.get("schema") == "agnxiv.final-machine-readiness/1", "schema")
    require(payload.get("version") == "0.2.0", "version")
    require(payload.get("candidate_commit") == CANDIDATE, "candidate")
    require(payload.get("protocol_commit") == PROTOCOL, "protocol")

    pr = payload.get("pull_request")
    require(isinstance(pr, dict), "PR block")
    require(
        pr
        == {
            "number": 50,
            "state": "open",
            "draft": True,
            "merged": False,
            "mergeable": True,
            "head_at_observation": CANDIDATE,
        },
        "PR state",
    )

    release = payload.get("release_state")
    require(isinstance(release, dict), "release state")
    require(release.get("v0.2.0") == "absent", "v0.2.0 already exists")
    require(release.get("public_tags") == ["v0.1.0"], "public release set")

    workflows = payload.get("workflows")
    require(isinstance(workflows, list), "workflow block")
    require(len(workflows) == len(WORKFLOWS), "workflow count")
    by_name = {item.get("name"): item for item in workflows if isinstance(item, dict)}
    require(set(by_name) == set(WORKFLOWS), "workflow closure")
    for name, run_id in WORKFLOWS.items():
        item = by_name[name]
        require(item.get("id") == run_id, f"workflow ID: {name}")
        require(item.get("status") == "completed", f"workflow status: {name}")
        require(item.get("conclusion") == "success", f"workflow result: {name}")
        require(item.get("head") == CANDIDATE, f"workflow head: {name}")

    artifacts = payload.get("artifacts")
    require(isinstance(artifacts, list), "artifact block")
    require(len(artifacts) == len(ARTIFACTS), "artifact count")
    by_name = {item.get("name"): item for item in artifacts if isinstance(item, dict)}
    require(set(by_name) == set(ARTIFACTS), "artifact closure")
    for name, (artifact_id, digest) in ARTIFACTS.items():
        item = by_name[name]
        require(item.get("id") == artifact_id, f"artifact ID: {name}")
        require(item.get("sha256") == digest and sha256(digest), f"artifact digest: {name}")
        require(item.get("expired") is False, f"artifact expired: {name}")
        require(item.get("head") == CANDIDATE, f"artifact head: {name}")

    byte_audit = payload.get("current_byte_audit")
    require(isinstance(byte_audit, dict), "byte audit")
    require(byte_audit.get("status") == "passed", "byte audit failed")
    require(byte_audit.get("candidate_commit") == CANDIDATE, "byte audit head")
    require(byte_audit.get("candidate_artifact_id") == ARTIFACTS["agnxiv-v0.2.0-release-candidate"][0], "byte candidate ID")
    require(byte_audit.get("review_artifact_id") == ARTIFACTS["agnxiv-v0.2.0-independent-review"][0], "byte review ID")
    require(byte_audit.get("candidate_zip_sha256") == ARTIFACTS["agnxiv-v0.2.0-release-candidate"][1], "candidate bytes")
    require(byte_audit.get("review_zip_sha256") == ARTIFACTS["agnxiv-v0.2.0-independent-review"][1], "review bytes")
    require(byte_audit.get("result_sha256") == "8a036169293b376c297046de7ff4d4639e5849d54c5dd662c6077030034e4623", "byte audit result")
    require(byte_audit.get("python_modules_equal") == 43, "module parity")
    require(byte_audit.get("wheel_sdist_python_bytes_equal") is True, "source parity")
    require(byte_audit.get("external_identities_verified") is True, "external identity")
    require(byte_audit.get("real_verdicts") == ["UNABLE_TO_VERIFY", "UNABLE_TO_VERIFY"], "unsafe real verdict")
    require(byte_audit.get("stress_attacks") == 192 and byte_audit.get("stress_false_passes") == 0, "byte stress")
    require(byte_audit.get("controls") == 32 and byte_audit.get("control_false_rejects") == 0, "byte controls")
    require(byte_audit.get("published_release") is False, "publication claim")

    wheelhouse = payload.get("offline_wheelhouse")
    require(isinstance(wheelhouse, dict), "wheelhouse")
    require(wheelhouse.get("candidate_commit") == CANDIDATE, "wheelhouse head")
    require(wheelhouse.get("artifact_id") == ARTIFACTS["agnxiv-v0.2.0-offline-wheelhouse"][0], "wheelhouse ID")
    require(wheelhouse.get("outer_sha256") == ARTIFACTS["agnxiv-v0.2.0-offline-wheelhouse"][1], "wheelhouse outer digest")
    require(wheelhouse.get("inner_sha256") == "fab1d18989de3d4fbd23cb9e8a748ec3f80db413e15d56f558ecebc02c3a29e4", "wheelhouse inner digest")
    require(wheelhouse.get("target") == {"implementation": "CPython", "python": "3.11", "system": "Linux", "machine": "x86_64"}, "wheelhouse target")
    require(wheelhouse.get("projects") == 14 and wheelhouse.get("inner_members") == 17, "wheelhouse closure")
    require(wheelhouse.get("outer_members") == 5, "wheelhouse outer closure")
    require(wheelhouse.get("manifest_matches_embedded") is True, "wheelhouse manifest parity")
    require(wheelhouse.get("installer_matches_repository") is True, "wheelhouse installer parity")
    require(wheelhouse.get("normal_optimized_byte_identical") is True, "wheelhouse optimized parity")
    require(wheelhouse.get("network_index_disabled") is True, "package index enabled")
    require(wheelhouse.get("install_success") is True, "offline install")
    require(wheelhouse.get("pip_check") is True, "pip check")
    require(wheelhouse.get("installed_version") == "0.2.0", "installed version")
    require(wheelhouse.get("cli_help") is True and wheelhouse.get("doctor_ready") is True, "CLI readiness")
    require(wheelhouse.get("stress_attacks") == 192 and wheelhouse.get("stress_false_passes") == 0, "wheelhouse stress")
    require(wheelhouse.get("stress_families") == 6, "wheelhouse stress families")

    review = payload.get("human_review")
    require(isinstance(review, dict), "human review")
    publication_blockers: list[str] = []
    if review.get("status") == "approved":
        require(isinstance(review.get("reviewer"), str) and review["reviewer"].strip(), "reviewer")
        require(review.get("candidate_commit") == CANDIDATE, "review head")
        require(sha256(review.get("review_sha256")), "review digest")
    else:
        require(review == {"status": "pending"}, "human review state")
        publication_blockers.append("independent_human_security_review_pending")

    decision = {
        "schema": "agnxiv.final-machine-readiness-decision/1",
        "structurally_valid": True,
        "machine_release_ready": True,
        "machine_blockers": [],
        "release_authorized": False,
        "publication_blockers": publication_blockers,
        "candidate_commit": CANDIDATE,
        "workflow_successes": len(workflows),
        "artifact_byte_audits": 3,
        "byte_stress_attacks": byte_audit["stress_attacks"],
        "wheelhouse_stress_attacks": wheelhouse["stress_attacks"],
    }
    require(decision == payload.get("expected_decision"), "expected decision")
    return decision


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
