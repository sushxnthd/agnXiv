#!/usr/bin/env python3
"""Independent static and event-matrix audit of release-candidate identity."""
from __future__ import annotations

import argparse
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release-candidate.yml"
SHA_RE = re.compile(r"[0-9a-f]{40}")


def independently_accepts(
    event: str,
    github_sha: str,
    pr_head: str,
    candidate: str,
    checkout: str,
) -> bool:
    if event not in {"pull_request", "push", "workflow_dispatch"}:
        return False
    if SHA_RE.fullmatch(github_sha) is None:
        return False
    if event == "pull_request":
        if SHA_RE.fullmatch(pr_head) is None:
            return False
        canonical = pr_head
    else:
        canonical = github_sha
    return candidate == canonical and checkout == canonical


def audit() -> dict:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    expression = "CANDIDATE_COMMIT: ${{ github.event.pull_request.head.sha || github.sha }}"
    checks = {
        "one_canonical_candidate_definition": workflow.count(expression) == 1,
        "one_candidate_definition_total": workflow.count("CANDIDATE_COMMIT:") == 1,
        "checkout_uses_candidate": "ref: ${{ env.CANDIDATE_COMMIT }}" in workflow,
        "post_checkout_verifier_present": (
            "verify_release_candidate_identity.py verify" in workflow
            and '"$(git rev-parse HEAD)"' in workflow
        ),
        "identity_report_preserved": (
            "/tmp/agnxiv-v0.2.0-candidate-identity.json" in workflow
        ),
        "raw_github_sha_not_reused": workflow.count("github.sha") == 1,
    }

    merge_sha, branch_sha, other_sha = "a" * 40, "b" * 40, "c" * 40
    total = accepted = false_passes = false_rejects = 0
    for event, identity_ok, candidate_ok, checkout_ok in itertools.product(
        ("pull_request", "push", "workflow_dispatch"),
        (False, True),
        (False, True),
        (False, True),
    ):
        total += 1
        canonical = branch_sha if event == "pull_request" else merge_sha
        github_sha = merge_sha if identity_ok else "invalid"
        pr_head = branch_sha if identity_ok else "invalid"
        candidate = canonical if candidate_ok else other_sha
        checkout = canonical if checkout_ok else other_sha
        observed = independently_accepts(event, github_sha, pr_head, candidate, checkout)
        expected = identity_ok and candidate_ok and checkout_ok
        accepted += observed
        false_passes += observed and not expected
        false_rejects += expected and not observed

    matrix = {
        "total_cases": total,
        "accepted_controls": accepted,
        "rejected_cases": total - accepted,
        "false_passes": false_passes,
        "false_rejects": false_rejects,
    }
    passed = all(checks.values()) and false_passes == 0 and false_rejects == 0
    return {
        "schema": "agnxiv.release-candidate-identity-audit/1",
        "production_imports": 0,
        "static_contract": checks,
        "event_matrix": matrix,
        "passed": passed,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/v020_release_candidate_identity/audit.json"),
    )
    args = parser.parse_args()
    report = audit()
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
