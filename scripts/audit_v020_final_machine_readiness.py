#!/usr/bin/env python3
"""Independent mutation audit for the v0.2.0 machine-readiness packet."""

from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path
from typing import Any, Callable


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
    "agnxiv-v0.2.0-release-candidate": [15766191089, "a4b9dfdf86d2f33f184a744f57fafa07e706d1923762fc3c68a09bc58507b782"],
    "agnxiv-v0.2.0-independent-review": [15763769298, "9baaf9a9262efb66445ecbf980016b5a4daa260cb7a43accd06b90fbc513c429"],
    "agnxiv-v0.2.0-offline-wheelhouse": [15764533959, "73ddd2aa61bb495188dbb81bb38ac28586f40b78f0cf86f9d8171d80ed980201"],
}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class AuditError(ValueError):
    pass


def check(condition: bool, message: str = "audit rejected packet") -> None:
    if not condition:
        raise AuditError(message)


def hexadecimal(value: object) -> bool:
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def audit(payload: dict[str, Any]) -> dict[str, Any]:
    check(payload["schema"] == "agnxiv.final-machine-readiness/1")
    check(payload["version"] == "0.2.0")
    check(payload["candidate_commit"] == CANDIDATE)
    check(payload["protocol_commit"] == PROTOCOL)
    check(payload["pull_request"] == {
        "number": 50, "state": "open", "draft": True, "merged": False,
        "mergeable": True, "head_at_observation": CANDIDATE,
    })
    check(payload["release_state"] == {"v0.2.0": "absent", "public_tags": ["v0.1.0"]})

    workflows = payload["workflows"]
    check(len(workflows) == 17)
    check({item["name"]: item["id"] for item in workflows} == WORKFLOWS)
    check(len({item["id"] for item in workflows}) == 17)
    check(all(item["status"] == "completed" and item["conclusion"] == "success" for item in workflows))
    check(all(item["head"] == CANDIDATE for item in workflows))

    artifacts = payload["artifacts"]
    check(len(artifacts) == 3 and len({item["name"] for item in artifacts}) == 3)
    for item in artifacts:
        artifact_id, digest = ARTIFACTS[item["name"]]
        check(item["id"] == artifact_id)
        check(item["sha256"] == digest and hexadecimal(digest))
        check(item["expired"] is False and item["head"] == CANDIDATE)

    byte = payload["current_byte_audit"]
    check(byte["status"] == "passed" and byte["candidate_commit"] == CANDIDATE)
    check(byte["candidate_artifact_id"] == 15766191089 and byte["review_artifact_id"] == 15763769298)
    check(byte["candidate_zip_sha256"] == ARTIFACTS["agnxiv-v0.2.0-release-candidate"][1])
    check(byte["review_zip_sha256"] == ARTIFACTS["agnxiv-v0.2.0-independent-review"][1])
    check(byte["result_sha256"] == "8a036169293b376c297046de7ff4d4639e5849d54c5dd662c6077030034e4623")
    check(byte["python_modules_equal"] == 43 and byte["wheel_sdist_python_bytes_equal"] is True)
    check(byte["external_identities_verified"] is True)
    check(byte["real_verdicts"] == ["UNABLE_TO_VERIFY", "UNABLE_TO_VERIFY"])
    check([byte["stress_attacks"], byte["stress_false_passes"], byte["controls"], byte["control_false_rejects"]] == [192, 0, 32, 0])
    check(byte["published_release"] is False)

    wheelhouse = payload["offline_wheelhouse"]
    check(wheelhouse["candidate_commit"] == CANDIDATE and wheelhouse["artifact_id"] == 15764533959)
    check(wheelhouse["outer_sha256"] == ARTIFACTS["agnxiv-v0.2.0-offline-wheelhouse"][1])
    check(wheelhouse["inner_sha256"] == "fab1d18989de3d4fbd23cb9e8a748ec3f80db413e15d56f558ecebc02c3a29e4")
    check(wheelhouse["target"] == {"implementation": "CPython", "python": "3.11", "system": "Linux", "machine": "x86_64"})
    check([wheelhouse["projects"], wheelhouse["inner_members"], wheelhouse["outer_members"]] == [14, 17, 5])
    check(all(wheelhouse[key] is True for key in [
        "manifest_matches_embedded", "installer_matches_repository",
        "normal_optimized_byte_identical", "network_index_disabled",
        "install_success", "pip_check", "cli_help", "doctor_ready",
    ]))
    check(wheelhouse["installed_version"] == "0.2.0")
    check([wheelhouse["stress_attacks"], wheelhouse["stress_false_passes"], wheelhouse["stress_families"]] == [192, 0, 6])

    human = payload["human_review"]
    blockers = []
    if human["status"] == "approved":
        check(bool(human["reviewer"].strip()))
        check(human["candidate_commit"] == CANDIDATE)
        check(hexadecimal(human["review_sha256"]))
    else:
        check(human == {"status": "pending"})
        blockers.append("independent_human_security_review_pending")

    return {
        "structurally_valid": True,
        "machine_release_ready": True,
        "machine_blockers": [],
        "release_authorized": False,
        "publication_blockers": blockers,
    }


def changed(payload: dict[str, Any], mutation: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    result = copy.deepcopy(payload)
    mutation(result)
    result.pop("expected_decision", None)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("decision", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    decision = json.loads(args.decision.read_text(encoding="utf-8"))
    real = audit(payload)
    check(all(real[key] == decision[key] for key in real), "primary mismatch")

    mutations: list[tuple[str, Callable[[dict[str, Any]], None]]] = [
        ("schema", lambda x: x.__setitem__("schema", "wrong")),
        ("version", lambda x: x.__setitem__("version", "0.2.1")),
        ("candidate", lambda x: x.__setitem__("candidate_commit", "0" * 40)),
        ("protocol", lambda x: x.__setitem__("protocol_commit", "0" * 40)),
        ("pr_closed", lambda x: x["pull_request"].__setitem__("state", "closed")),
        ("pr_not_draft", lambda x: x["pull_request"].__setitem__("draft", False)),
        ("pr_merged", lambda x: x["pull_request"].__setitem__("merged", True)),
        ("pr_conflicted", lambda x: x["pull_request"].__setitem__("mergeable", False)),
        ("release_present", lambda x: x["release_state"].__setitem__("v0.2.0", "public")),
        ("workflow_missing", lambda x: x["workflows"].pop()),
        ("workflow_duplicate", lambda x: x["workflows"].append(copy.deepcopy(x["workflows"][0]))),
        ("workflow_failure", lambda x: x["workflows"][0].__setitem__("conclusion", "failure")),
        ("workflow_pending", lambda x: x["workflows"][0].__setitem__("status", "queued")),
        ("workflow_head", lambda x: x["workflows"][0].__setitem__("head", "0" * 40)),
        ("workflow_id", lambda x: x["workflows"][0].__setitem__("id", 1)),
        ("artifact_missing", lambda x: x["artifacts"].pop()),
        ("artifact_id", lambda x: x["artifacts"][0].__setitem__("id", 1)),
        ("artifact_digest", lambda x: x["artifacts"][0].__setitem__("sha256", "0" * 64)),
        ("artifact_expired", lambda x: x["artifacts"][0].__setitem__("expired", True)),
        ("artifact_head", lambda x: x["artifacts"][0].__setitem__("head", "0" * 40)),
        ("byte_status", lambda x: x["current_byte_audit"].__setitem__("status", "failed")),
        ("byte_head", lambda x: x["current_byte_audit"].__setitem__("candidate_commit", "0" * 40)),
        ("byte_digest", lambda x: x["current_byte_audit"].__setitem__("candidate_zip_sha256", "0" * 64)),
        ("byte_result", lambda x: x["current_byte_audit"].__setitem__("result_sha256", "0" * 64)),
        ("module_parity", lambda x: x["current_byte_audit"].__setitem__("python_modules_equal", 42)),
        ("unsafe_verdict", lambda x: x["current_byte_audit"]["real_verdicts"].__setitem__(0, "VERIFIED")),
        ("byte_false_pass", lambda x: x["current_byte_audit"].__setitem__("stress_false_passes", 1)),
        ("control_reject", lambda x: x["current_byte_audit"].__setitem__("control_false_rejects", 1)),
        ("wheelhouse_head", lambda x: x["offline_wheelhouse"].__setitem__("candidate_commit", "0" * 40)),
        ("wheelhouse_digest", lambda x: x["offline_wheelhouse"].__setitem__("inner_sha256", "0" * 64)),
        ("wheelhouse_target", lambda x: x["offline_wheelhouse"]["target"].__setitem__("python", "3.12")),
        ("wheelhouse_project", lambda x: x["offline_wheelhouse"].__setitem__("projects", 13)),
        ("manifest_parity", lambda x: x["offline_wheelhouse"].__setitem__("manifest_matches_embedded", False)),
        ("index_enabled", lambda x: x["offline_wheelhouse"].__setitem__("network_index_disabled", False)),
        ("install_failed", lambda x: x["offline_wheelhouse"].__setitem__("install_success", False)),
        ("doctor_failed", lambda x: x["offline_wheelhouse"].__setitem__("doctor_ready", False)),
        ("wheelhouse_false_pass", lambda x: x["offline_wheelhouse"].__setitem__("stress_false_passes", 1)),
        ("unproved_review", lambda x: x.__setitem__("human_review", {"status": "approved"})),
    ]
    rejected = []
    for name, mutation in mutations:
        try:
            audit(changed(payload, mutation))
        except (AuditError, KeyError, TypeError):
            rejected.append(name)
    check(len(rejected) == len(mutations), "mutation false pass")

    approved = copy.deepcopy(payload)
    approved.pop("expected_decision", None)
    approved["human_review"] = {
        "status": "approved", "reviewer": "independent-reviewer",
        "candidate_commit": CANDIDATE, "review_sha256": "a" * 64,
    }
    approved_result = audit(approved)
    check(approved_result["machine_release_ready"] is True, "approved control")
    check(approved_result["release_authorized"] is False, "audit authorized release")
    check(approved_result["publication_blockers"] == [], "approved blocker")

    output = {
        "schema": "agnxiv.final-machine-readiness-audit/1",
        "status": "passed",
        "real_decision": real,
        "attack_cases": len(mutations),
        "attack_false_passes": 0,
        "valid_pending_review_controls": 1,
        "valid_approved_review_controls": 1,
        "approved_review_still_authorizes_release": False,
        "independence": "zero-primary-import reconstruction and mutation matrix",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
