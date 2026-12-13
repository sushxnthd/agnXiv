from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path
from typing import Any, Callable


CANDIDATE = "aa57bc4c4aa05ee2c0c7433c55c1ed648c94fbc3"
NAMES = sorted(
    [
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
    ]
)
ARTIFACTS = {
    "agnxiv-v0.2.0-release-candidate": [
        16632315150,
        "9b0e344a49c135c689bc4ff6782ccd48ecb3abe8a1e9e81402238c876db5f613",
    ],
    "agnxiv-v0.2.0-independent-review": [
        16631991037,
        "59509f03c38257c9d33f95764bdc4c86cc94bd44de9b94f13e594a43cdd7dec7",
    ],
    "agnxiv-v0.2.0-offline-wheelhouse": [
        16631314204,
        "92044b7cbfe933dfad8249a106fca8a585e3bdc06dbf166ca4bfff8e263c3010",
    ],
}
BLOCKERS = [
    "independent_human_security_review_pending",
    "real_governance_authorization_pending",
    "real_owner_release_authorization_pending",
]


class AuditError(ValueError):
    pass


def check(condition: bool) -> None:
    if not condition:
        raise AuditError("independent audit rejected input")


def digest(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def reconstruct(payload: dict[str, Any]) -> dict[str, Any]:
    check(payload["schema"] == "agnxiv.exact-head-release-closure/1")
    check(payload["version"] == "0.2.0")
    check(payload["candidate_commit"] == CANDIDATE)
    check(payload["branch"] == "hardening/scoped-environment-recovery")
    check(
        payload["pull_request"]
        == {"number": 50, "state": "open", "draft": True, "merged": False}
    )
    check(payload["tag"] == {"name": "v0.2.0", "state": "absent"})

    lineage = payload["security_lineage"]
    check(len(lineage) == 3)
    check(
        sorted(item["commit"] for item in lineage)
        == sorted(
            [
                "446d8b750ca2d6d5a9aed715d99e1c3a854caee1",
                "312e82dbc49c812338e5122b56fd693586f0cac8",
                "318c244344a1be3e5c713c3d8f4112e1c716eac9",
            ]
        )
    )
    check(all(item["is_ancestor"] is True for item in lineage))

    workflows = payload["workflows"]
    check(len(workflows) == len(NAMES))
    check(sorted(item["name"] for item in workflows) == NAMES)
    check(len({item["id"] for item in workflows}) == len(NAMES))
    check(all(item["status"] == "completed" for item in workflows))
    check(all(item["conclusion"] == "success" for item in workflows))
    check(all(item["head"] == CANDIDATE for item in workflows))

    artifacts = payload["artifacts"]
    check(len(artifacts) == len(ARTIFACTS))
    check(len({item["name"] for item in artifacts}) == len(ARTIFACTS))
    for item in artifacts:
        expected_id, expected_digest = ARTIFACTS[item["name"]]
        check(item["id"] == expected_id)
        check(item["github_sha256"] == expected_digest)
        check(item["downloaded_sha256"] == expected_digest)
        check(item["head"] == CANDIDATE)
        check(item["expired"] is False)

    review = payload["fresh_review_bundle"]
    check(review["candidate_commit"] == CANDIDATE)
    check(all(digest(review[key]) for key in [
        "bundle_sha256", "primary_result_sha256",
        "independent_result_sha256", "stress_result_sha256",
    ]))
    check(review["primary_accepted"] is True)
    check(review["independent_passed"] is True)
    check(review["wheel_python_modules"] == review["sdist_python_modules"] == 44)
    check(review["final_verdict"] == "UNABLE_TO_VERIFY")
    check(review["false_pass"] is False)
    check(
        [review["stress_attacks"], review["stress_false_passes"], review["valid_controls"]]
        == [192, 0, 32]
    )

    offline = payload["offline_wheelhouse"]
    check(offline["candidate_commit"] == CANDIDATE)
    check(all(digest(offline[key]) for key in [
        "archive_sha256", "inner_archive_sha256", "manifest_sha256",
        "hosted_install_result_sha256", "hosted_stress_result_sha256",
    ]))
    check(offline["version"] == "0.2.0")
    check(offline["network_index_disabled"] is True)
    check(offline["hosted_install_success"] is True)
    check(offline["pip_check_passed"] is True)
    check(offline["doctor_ready"] is True)
    check(offline["fresh_byte_verification"] == "passed")
    check(
        offline["target"]
        == {"implementation": "CPython", "python": "3.11", "system": "Linux", "machine": "x86_64"}
    )
    check(
        offline["local_install_replay"]
        == {
            "status": "not_applicable",
            "reason": "review_runner_python_3.12_not_frozen_cpython_3.11_target",
        }
    )

    check(
        payload["publication_gates"]
        == {
            "independent_human_security_review": "pending",
            "real_governance_authorization": "pending",
            "real_owner_release_authorization": "pending",
        }
    )
    return {
        "candidate_commit": CANDIDATE,
        "machine_release_ready": True,
        "release_authorized": False,
        "workflow_successes": 17,
        "artifact_bytes_verified": 3,
        "review_attack_false_passes": 0,
        "final_scientific_verdict": "UNABLE_TO_VERIFY",
        "publication_blockers": BLOCKERS,
        "tag_present": False,
    }


def changed(
    payload: dict[str, Any], mutation: Callable[[dict[str, Any]], None]
) -> dict[str, Any]:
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
    real = reconstruct(payload)
    check(all(decision.get(key) == value for key, value in real.items()))

    mutations: list[tuple[str, Callable[[dict[str, Any]], None]]] = [
        ("candidate", lambda x: x.__setitem__("candidate_commit", "0" * 40)),
        ("pr_closed", lambda x: x["pull_request"].__setitem__("state", "closed")),
        ("pr_not_draft", lambda x: x["pull_request"].__setitem__("draft", False)),
        ("tag_present", lambda x: x["tag"].__setitem__("state", "public")),
        ("lineage_false", lambda x: x["security_lineage"][0].__setitem__("is_ancestor", False)),
        ("lineage_commit", lambda x: x["security_lineage"][0].__setitem__("commit", "0" * 40)),
        ("workflow_missing", lambda x: x["workflows"].pop()),
        ("workflow_duplicate", lambda x: x["workflows"].append(copy.deepcopy(x["workflows"][0]))),
        ("workflow_failed", lambda x: x["workflows"][0].__setitem__("conclusion", "failure")),
        ("workflow_pending", lambda x: x["workflows"][0].__setitem__("status", "in_progress")),
        ("workflow_head", lambda x: x["workflows"][0].__setitem__("head", "0" * 40)),
        ("artifact_missing", lambda x: x["artifacts"].pop()),
        ("artifact_id", lambda x: x["artifacts"][0].__setitem__("id", 1)),
        ("artifact_github_digest", lambda x: x["artifacts"][0].__setitem__("github_sha256", "0" * 64)),
        ("artifact_download_digest", lambda x: x["artifacts"][0].__setitem__("downloaded_sha256", "0" * 64)),
        ("artifact_expired", lambda x: x["artifacts"][0].__setitem__("expired", True)),
        ("review_commit", lambda x: x["fresh_review_bundle"].__setitem__("candidate_commit", "0" * 40)),
        ("review_rejected", lambda x: x["fresh_review_bundle"].__setitem__("primary_accepted", False)),
        ("audit_failed", lambda x: x["fresh_review_bundle"].__setitem__("independent_passed", False)),
        ("false_verdict", lambda x: x["fresh_review_bundle"].__setitem__("final_verdict", "VERIFIED")),
        ("false_pass", lambda x: x["fresh_review_bundle"].__setitem__("stress_false_passes", 1)),
        ("module_mismatch", lambda x: x["fresh_review_bundle"].__setitem__("sdist_python_modules", 43)),
        ("wheelhouse_commit", lambda x: x["offline_wheelhouse"].__setitem__("candidate_commit", "0" * 40)),
        ("network_enabled", lambda x: x["offline_wheelhouse"].__setitem__("network_index_disabled", False)),
        ("install_failed", lambda x: x["offline_wheelhouse"].__setitem__("hosted_install_success", False)),
        ("doctor_failed", lambda x: x["offline_wheelhouse"].__setitem__("doctor_ready", False)),
        ("byte_unverified", lambda x: x["offline_wheelhouse"].__setitem__("fresh_byte_verification", "missing")),
        ("review_claim", lambda x: x["publication_gates"].__setitem__("independent_human_security_review", "approved")),
        ("governance_claim", lambda x: x["publication_gates"].__setitem__("real_governance_authorization", "approved")),
        ("owner_claim", lambda x: x["publication_gates"].__setitem__("real_owner_release_authorization", "approved")),
    ]
    rejected = []
    for name, mutation in mutations:
        try:
            reconstruct(changed(payload, mutation))
        except (AuditError, KeyError, TypeError):
            rejected.append(name)
    check(len(rejected) == len(mutations))
    check(real["release_authorized"] is False)

    result = {
        "schema": "agnxiv.exact-head-release-closure-audit/1",
        "status": "passed",
        "candidate_commit": CANDIDATE,
        "primary_decision_matched": True,
        "attack_cases": len(mutations),
        "attack_false_passes": 0,
        "machine_release_ready": True,
        "release_authorized": False,
        "publication_blockers": BLOCKERS,
        "independence": "zero-primary-import reconstruction and mutation matrix",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
