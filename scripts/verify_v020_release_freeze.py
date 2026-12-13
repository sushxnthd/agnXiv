from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


IMPLEMENTATION = "e745c7d4014dbe3af919d9796b9ebc6f368505bc"
CANDIDATE = "32fe60505d58d28cd1a86e650b909833547c309d"
PROTOCOL = "792261088f5cf98104d6e74bc36b518b340c1ddb"
ALLOWED_FILES = {
    "RESEARCH_ACTIVITY.md",
    "docs/V020_FINAL_HEAD_EXTERNAL_CONSUMER_AUDIT.md",
    "results/v020_final_head_external_consumer/audit.json",
    "scripts/audit_v020_final_head_external_consumer.py",
}
WORKFLOWS = {
    "release", "sandbox-boundary", "scientific-validation", "evidence-integrity",
    "ops-slo-monitor", "external-benchmark", "CLI real-paper acceptance", "test",
    "security-audit", "service-image", "production-gate", "v0.2.0 release candidate",
    "deepwalk-auto", "zero-manifest-real-paper", "external-security-review",
    "generate-service-lock", "research-diagnostic",
}
ARTIFACTS = {
    "agnxiv-v0.2.0-release-candidate": (15683869868, "23bd7ddc33e4ceaf8900873db0390b66cd665f3a7d643957d81aa12f31375a1e"),
    "agnxiv-v0.2.0-independent-review": (15684250975, "6b7f98957822c9a1129f8d0b6f02047babc5fc594206ff08a7fae814bb6ca6f7"),
}
PRIOR_AUDIT = "3958ffad58510be3921ba54a0d98823142325f08cb2e175da62714fdaa5d349e"


class FreezeError(ValueError):
    pass


def require(value: bool, message: str) -> None:
    if not value:
        raise FreezeError(message)


def sha(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def verify(payload: dict[str, Any]) -> dict[str, Any]:
    require(payload.get("schema") == "agnxiv.release-freeze/1", "schema mismatch")
    require(payload.get("version") == "0.2.0", "version mismatch")
    require(payload.get("implementation_head") == IMPLEMENTATION, "implementation head mismatch")
    require(payload.get("frozen_candidate_head") == CANDIDATE, "candidate head mismatch")
    require(payload.get("protocol_commit") == PROTOCOL, "protocol commit mismatch")

    compare = payload.get("compare")
    require(isinstance(compare, dict), "compare block missing")
    require(compare.get("status") == "ahead", "compare status mismatch")
    require(compare.get("ahead_by") == compare.get("total_commits") == 4, "commit count mismatch")
    require(compare.get("behind_by") == 0, "candidate is behind implementation")
    require(compare.get("merge_base") == IMPLEMENTATION, "merge base mismatch")
    require(set(compare.get("changed_files", [])) == ALLOWED_FILES, "changed-file closure mismatch")
    require(len(compare.get("changed_files", [])) == len(ALLOWED_FILES), "duplicate changed file")

    pr = payload.get("pull_request")
    require(isinstance(pr, dict), "PR state missing")
    require(pr.get("number") == 50 and pr.get("state") == "open", "PR identity/state mismatch")
    require(pr.get("draft") is True and pr.get("merged") is False, "PR is not draft/unmerged")
    require(pr.get("mergeable") is True, "PR is not mergeable")
    require(pr.get("head_at_freeze") == CANDIDATE, "PR head mismatch")

    tag = payload.get("tag")
    require(tag == {"name": "v0.2.0", "state": "absent"}, "tag is present or malformed")

    workflows = payload.get("workflows")
    require(isinstance(workflows, list), "workflow list missing")
    names = [item.get("name") for item in workflows if isinstance(item, dict)]
    require(set(names) == WORKFLOWS and len(names) == len(WORKFLOWS), "workflow closure mismatch")
    for item in workflows:
        require(item.get("status") == "completed", "workflow not completed")
        require(item.get("conclusion") == "success", "workflow did not succeed")
        require(item.get("head") == CANDIDATE, "workflow head mismatch")
        require(isinstance(item.get("id"), int) and item["id"] > 0, "workflow ID invalid")

    artifacts = payload.get("artifacts")
    require(isinstance(artifacts, list), "artifact list missing")
    by_name = {item.get("name"): item for item in artifacts if isinstance(item, dict)}
    require(set(by_name) == set(ARTIFACTS) and len(artifacts) == len(ARTIFACTS), "artifact closure mismatch")
    for name, (artifact_id, digest) in ARTIFACTS.items():
        item = by_name[name]
        require(item.get("id") == artifact_id, "artifact ID mismatch")
        require(item.get("digest") == digest and sha(digest), "artifact digest mismatch")
        require(item.get("expired") is False, "artifact expired")
        require(item.get("head") == CANDIDATE, "artifact head mismatch")

    prior = payload.get("prior_consumer_audit")
    require(isinstance(prior, dict), "prior audit missing")
    require(prior.get("result_sha256") == PRIOR_AUDIT, "prior audit hash mismatch")
    require(prior.get("candidate_commit") == IMPLEMENTATION, "prior audit commit mismatch")
    require(prior.get("status") == "passed" and prior.get("published_release") is False, "prior audit status mismatch")
    require(prior.get("final_verdict") == "UNABLE_TO_VERIFY", "prior verdict is not conservative")
    require(prior.get("python_modules_equal") == 43, "prior parity mismatch")
    require(prior.get("stress_attacks") == 192 and prior.get("stress_false_passes") == 0, "prior stress mismatch")
    require(prior.get("valid_controls") == 32, "prior controls mismatch")

    blockers: list[str] = []
    byte_audit = payload.get("current_byte_audit")
    require(isinstance(byte_audit, dict), "current byte audit missing")
    if byte_audit.get("status") == "passed":
        require(byte_audit.get("candidate_commit") == CANDIDATE, "byte-audit commit mismatch")
        require(sha(byte_audit.get("candidate_zip_sha256")), "candidate byte hash missing")
        require(sha(byte_audit.get("review_zip_sha256")), "review byte hash missing")
        require(sha(byte_audit.get("result_sha256")), "byte-audit result hash missing")
        require(byte_audit.get("false_passes") == 0, "byte audit false-passed")
    else:
        require(byte_audit.get("status") == "unavailable", "unknown byte-audit state")
        require(byte_audit.get("reason") == "artifact_download_http_503", "byte-audit failure reason mismatch")
        require(byte_audit.get("candidate_download_attempts", 0) >= 1, "candidate download was not attempted")
        require(byte_audit.get("review_download_attempts", 0) >= 1, "review download was not attempted")
        blockers.append("current_head_independent_byte_audit_unavailable")

    review = payload.get("human_review")
    require(isinstance(review, dict), "human review state missing")
    if review.get("status") == "approved":
        require(isinstance(review.get("reviewer"), str) and review["reviewer"].strip(), "reviewer missing")
        require(sha(review.get("review_sha256")), "review hash missing")
        require(review.get("candidate_commit") == CANDIDATE, "review commit mismatch")
    else:
        require(review == {"status": "pending"}, "unknown human review state")
        blockers.append("independent_human_review_pending")

    machine_ready = not blockers
    result = {
        "schema": "agnxiv.release-freeze-decision/1",
        "structurally_valid": True,
        "machine_release_ready": machine_ready,
        "release_authorized": False,
        "frozen_candidate_head": CANDIDATE,
        "implementation_head": IMPLEMENTATION,
        "workflow_successes": len(workflows),
        "artifact_metadata_bound": len(artifacts),
        "runtime_changed_files": 0,
        "blockers": blockers,
    }
    expected = payload.get("expected_decision")
    if expected is not None:
        require(result["structurally_valid"] == expected.get("structurally_valid"), "expected structural decision mismatch")
        require(result["machine_release_ready"] == expected.get("machine_release_ready"), "expected readiness mismatch")
        require(result["release_authorized"] == expected.get("release_authorized"), "expected authorization mismatch")
        require(result["blockers"] == expected.get("blockers"), "expected blockers mismatch")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text())
    result = verify(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
