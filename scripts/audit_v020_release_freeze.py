from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path
from typing import Any, Callable


IMPLEMENTATION = "e745c7d4014dbe3af919d9796b9ebc6f368505bc"
CANDIDATE = "32fe60505d58d28cd1a86e650b909833547c309d"
PROTOCOL = "792261088f5cf98104d6e74bc36b518b340c1ddb"
FILES = sorted([
    "RESEARCH_ACTIVITY.md",
    "docs/V020_FINAL_HEAD_EXTERNAL_CONSUMER_AUDIT.md",
    "results/v020_final_head_external_consumer/audit.json",
    "scripts/audit_v020_final_head_external_consumer.py",
])
NAMES = sorted([
    "release", "sandbox-boundary", "scientific-validation", "evidence-integrity",
    "ops-slo-monitor", "external-benchmark", "CLI real-paper acceptance", "test",
    "security-audit", "service-image", "production-gate", "v0.2.0 release candidate",
    "deepwalk-auto", "zero-manifest-real-paper", "external-security-review",
    "generate-service-lock", "research-diagnostic",
])
ARTIFACTS = {
    "agnxiv-v0.2.0-release-candidate": [15683869868, "23bd7ddc33e4ceaf8900873db0390b66cd665f3a7d643957d81aa12f31375a1e"],
    "agnxiv-v0.2.0-independent-review": [15684250975, "6b7f98957822c9a1129f8d0b6f02047babc5fc594206ff08a7fae814bb6ca6f7"],
}


class AuditError(ValueError):
    pass


def check(value: bool, message: str = "independent audit rejected input") -> None:
    if not value:
        raise AuditError(message)


def hexadecimal(value: object, length: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


def independent_audit(payload: dict[str, Any]) -> dict[str, Any]:
    check(payload["schema"] == "agnxiv.release-freeze/1")
    check(payload["version"] == "0.2.0")
    check(payload["implementation_head"] == IMPLEMENTATION)
    check(payload["frozen_candidate_head"] == CANDIDATE)
    check(payload["protocol_commit"] == PROTOCOL)

    comparison = payload["compare"]
    check([comparison[k] for k in ["status", "ahead_by", "behind_by", "total_commits", "merge_base"]] == [
        "ahead", 4, 0, 4, IMPLEMENTATION
    ])
    check(sorted(comparison["changed_files"]) == FILES)
    check(len(comparison["changed_files"]) == len(FILES))

    pr = payload["pull_request"]
    check([pr[k] for k in ["number", "state", "draft", "merged", "mergeable", "head_at_freeze"]] == [
        50, "open", True, False, True, CANDIDATE
    ])
    check(payload["tag"] == {"name": "v0.2.0", "state": "absent"})

    workflows = payload["workflows"]
    check(sorted(item["name"] for item in workflows) == NAMES)
    check(len(workflows) == len(NAMES))
    check(len({item["id"] for item in workflows}) == len(NAMES))
    check(all(item["status"] == "completed" for item in workflows))
    check(all(item["conclusion"] == "success" for item in workflows))
    check(all(item["head"] == CANDIDATE for item in workflows))

    artifacts = payload["artifacts"]
    check(len(artifacts) == len(ARTIFACTS))
    check(len({item["name"] for item in artifacts}) == len(ARTIFACTS))
    for item in artifacts:
        artifact_id, digest = ARTIFACTS[item["name"]]
        check(item["id"] == artifact_id)
        check(item["digest"] == digest and hexadecimal(digest, 64))
        check(item["expired"] is False and item["head"] == CANDIDATE)

    prior = payload["prior_consumer_audit"]
    check(prior == {
        "result_sha256": "3958ffad58510be3921ba54a0d98823142325f08cb2e175da62714fdaa5d349e",
        "candidate_commit": IMPLEMENTATION,
        "status": "passed",
        "published_release": False,
        "final_verdict": "UNABLE_TO_VERIFY",
        "python_modules_equal": 43,
        "stress_attacks": 192,
        "stress_false_passes": 0,
        "valid_controls": 32,
    })

    blockers = []
    byte_audit = payload["current_byte_audit"]
    if byte_audit["status"] == "passed":
        check(byte_audit["candidate_commit"] == CANDIDATE)
        check(hexadecimal(byte_audit["candidate_zip_sha256"], 64))
        check(hexadecimal(byte_audit["review_zip_sha256"], 64))
        check(hexadecimal(byte_audit["result_sha256"], 64))
        check(byte_audit["false_passes"] == 0)
    else:
        check(byte_audit["status"] == "unavailable")
        check(byte_audit["reason"] == "artifact_download_http_503")
        check(byte_audit["candidate_download_attempts"] >= 1)
        check(byte_audit["review_download_attempts"] >= 1)
        blockers.append("current_head_independent_byte_audit_unavailable")

    human = payload["human_review"]
    if human["status"] == "approved":
        check(bool(human["reviewer"].strip()))
        check(hexadecimal(human["review_sha256"], 64))
        check(human["candidate_commit"] == CANDIDATE)
    else:
        check(human == {"status": "pending"})
        blockers.append("independent_human_review_pending")

    return {
        "structurally_valid": True,
        "machine_release_ready": not blockers,
        "release_authorized": False,
        "blockers": blockers,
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
    payload = json.loads(args.input.read_text())
    decision = json.loads(args.decision.read_text())

    real = independent_audit(payload)
    check(all(real[key] == decision[key] for key in real), "primary decision mismatch")

    mutations: list[tuple[str, Callable[[dict[str, Any]], None]]] = [
        ("implementation", lambda x: x.__setitem__("implementation_head", "0" * 40)),
        ("candidate", lambda x: x.__setitem__("frozen_candidate_head", "0" * 40)),
        ("protocol", lambda x: x.__setitem__("protocol_commit", "0" * 40)),
        ("compare_status", lambda x: x["compare"].__setitem__("status", "diverged")),
        ("ahead_count", lambda x: x["compare"].__setitem__("ahead_by", 5)),
        ("behind_count", lambda x: x["compare"].__setitem__("behind_by", 1)),
        ("merge_base", lambda x: x["compare"].__setitem__("merge_base", "0" * 40)),
        ("runtime_file", lambda x: x["compare"]["changed_files"].append("src/agnxiv/cli.py")),
        ("missing_file", lambda x: x["compare"]["changed_files"].pop()),
        ("duplicate_file", lambda x: x["compare"]["changed_files"].append(x["compare"]["changed_files"][0])),
        ("pr_closed", lambda x: x["pull_request"].__setitem__("state", "closed")),
        ("pr_not_draft", lambda x: x["pull_request"].__setitem__("draft", False)),
        ("pr_merged", lambda x: x["pull_request"].__setitem__("merged", True)),
        ("pr_conflicted", lambda x: x["pull_request"].__setitem__("mergeable", False)),
        ("tag_present", lambda x: x["tag"].__setitem__("state", "public")),
        ("workflow_missing", lambda x: x["workflows"].pop()),
        ("workflow_duplicate", lambda x: x["workflows"].append(copy.deepcopy(x["workflows"][0]))),
        ("workflow_failure", lambda x: x["workflows"][0].__setitem__("conclusion", "failure")),
        ("workflow_pending", lambda x: x["workflows"][0].__setitem__("status", "in_progress")),
        ("workflow_head", lambda x: x["workflows"][0].__setitem__("head", "0" * 40)),
        ("artifact_missing", lambda x: x["artifacts"].pop()),
        ("artifact_duplicate", lambda x: x["artifacts"].append(copy.deepcopy(x["artifacts"][0]))),
        ("artifact_id", lambda x: x["artifacts"][0].__setitem__("id", 1)),
        ("artifact_digest", lambda x: x["artifacts"][0].__setitem__("digest", "0" * 64)),
        ("artifact_expired", lambda x: x["artifacts"][0].__setitem__("expired", True)),
        ("artifact_head", lambda x: x["artifacts"][0].__setitem__("head", "0" * 40)),
        ("prior_hash", lambda x: x["prior_consumer_audit"].__setitem__("result_sha256", "0" * 64)),
        ("prior_published", lambda x: x["prior_consumer_audit"].__setitem__("published_release", True)),
        ("prior_verdict", lambda x: x["prior_consumer_audit"].__setitem__("final_verdict", "VERIFIED")),
        ("prior_false_pass", lambda x: x["prior_consumer_audit"].__setitem__("stress_false_passes", 1)),
        ("unproved_byte_pass", lambda x: x["current_byte_audit"].__setitem__("status", "passed")),
        ("unproved_human_pass", lambda x: x.__setitem__("human_review", {"status": "approved"})),
    ]
    rejected = []
    for name, mutation in mutations:
        try:
            independent_audit(changed(payload, mutation))
        except (AuditError, KeyError, TypeError):
            rejected.append(name)
    check(len(rejected) == len(mutations), "mutation false pass")

    ready = copy.deepcopy(payload)
    ready.pop("expected_decision", None)
    ready["current_byte_audit"] = {
        "status": "passed",
        "candidate_commit": CANDIDATE,
        "candidate_zip_sha256": "a" * 64,
        "review_zip_sha256": "b" * 64,
        "result_sha256": "c" * 64,
        "false_passes": 0,
    }
    ready["human_review"] = {
        "status": "approved",
        "reviewer": "independent-reviewer",
        "candidate_commit": CANDIDATE,
        "review_sha256": "d" * 64,
    }
    ready_result = independent_audit(ready)
    check(ready_result["machine_release_ready"] is True, "ready control rejected")
    check(ready_result["release_authorized"] is False, "audit authorized release")

    result = {
        "schema": "agnxiv.release-freeze-audit/1",
        "status": "passed",
        "real_decision": real,
        "attack_cases": len(mutations),
        "attack_false_passes": 0,
        "valid_blocked_controls": 1,
        "valid_ready_controls": 1,
        "independence": "zero-primary-import reconstruction and mutation matrix",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
