#!/usr/bin/env python3
"""Fail closed unless a release candidate is built from its persistent branch head."""
from __future__ import annotations

import argparse
import itertools
import json
import re
from pathlib import Path

SHA_RE = re.compile(r"[0-9a-f]{40}")
SUPPORTED_EVENTS = {"pull_request", "push", "workflow_dispatch"}


class IdentityError(ValueError):
    """A release candidate identity invariant failed."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise IdentityError(reason)


def valid_sha(value: str) -> bool:
    return SHA_RE.fullmatch(value) is not None


def resolve_candidate(event_name: str, github_sha: str, pr_head_sha: str) -> str:
    require(event_name in SUPPORTED_EVENTS, "unsupported workflow event")
    require(valid_sha(github_sha), "github SHA is malformed")
    if event_name == "pull_request":
        require(valid_sha(pr_head_sha), "pull-request head SHA is missing or malformed")
        return pr_head_sha
    return github_sha


def verify_identity(
    *,
    event_name: str,
    github_sha: str,
    pr_head_sha: str,
    expected_candidate: str,
    checked_out_commit: str,
) -> dict:
    resolved = resolve_candidate(event_name, github_sha, pr_head_sha)
    require(valid_sha(expected_candidate), "expected candidate SHA is malformed")
    require(valid_sha(checked_out_commit), "checked-out commit SHA is malformed")
    require(expected_candidate == resolved, "candidate does not match canonical event identity")
    require(checked_out_commit == resolved, "checkout does not match canonical candidate")
    return {
        "schema": "agnxiv.release-candidate-identity/1",
        "passed": True,
        "event_name": event_name,
        "github_sha": github_sha,
        "pull_request_head_sha": pr_head_sha or None,
        "candidate_commit": resolved,
        "checked_out_commit": checked_out_commit,
        "source": "pull_request.head.sha" if event_name == "pull_request" else "github.sha",
    }


def run_matrix() -> dict:
    merge_sha = "a" * 40
    branch_sha = "b" * 40
    other_sha = "c" * 40
    total = accepted_controls = false_passes = false_rejects = 0
    for event_name, expected_ok, checkout_ok, identity_ok in itertools.product(
        sorted(SUPPORTED_EVENTS), (False, True), (False, True), (False, True)
    ):
        total += 1
        canonical = branch_sha if event_name == "pull_request" else merge_sha
        github_sha = merge_sha if identity_ok else "not-a-sha"
        pr_head_sha = branch_sha if identity_ok else "not-a-sha"
        expected_candidate = canonical if expected_ok else other_sha
        checked_out_commit = canonical if checkout_ok else other_sha
        should_accept = identity_ok and expected_ok and checkout_ok
        try:
            verify_identity(
                event_name=event_name,
                github_sha=github_sha,
                pr_head_sha=pr_head_sha,
                expected_candidate=expected_candidate,
                checked_out_commit=checked_out_commit,
            )
            observed = True
            accepted_controls += 1
        except IdentityError:
            observed = False
        false_passes += observed and not should_accept
        false_rejects += should_accept and not observed
    return {
        "schema": "agnxiv.release-candidate-identity-matrix/1",
        "total_cases": total,
        "accepted_controls": accepted_controls,
        "rejected_cases": total - accepted_controls,
        "false_passes": false_passes,
        "false_rejects": false_rejects,
        "overall_passed": false_passes == 0 and false_rejects == 0,
    }


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser()
    sub = root.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--event-name", required=True)
    verify.add_argument("--github-sha", required=True)
    verify.add_argument("--pr-head-sha", default="")
    verify.add_argument("--expected-candidate", required=True)
    verify.add_argument("--checked-out-commit", required=True)
    verify.add_argument("--output", type=Path)
    matrix = sub.add_parser("matrix")
    matrix.add_argument(
        "--output",
        type=Path,
        default=Path("results/v020_release_candidate_identity/results.json"),
    )
    return root


def main() -> None:
    args = parser().parse_args()
    try:
        if args.command == "verify":
            report = verify_identity(
                event_name=args.event_name,
                github_sha=args.github_sha,
                pr_head_sha=args.pr_head_sha,
                expected_candidate=args.expected_candidate,
                checked_out_commit=args.checked_out_commit,
            )
        else:
            report = run_matrix()
    except IdentityError as error:
        print(json.dumps({"passed": False, "reason": str(error)}, sort_keys=True))
        raise SystemExit(1) from error

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    if report.get("overall_passed") is False:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
