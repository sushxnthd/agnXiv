#!/usr/bin/env python3
"""Fail-closed structural verification for an independent review receipt."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HANDOFF_KEYS = {
    "schema", "version", "candidate_commit", "pull_request", "review_bundle",
    "scope", "required_attack_classes", "residual_risk_questions", "authorization",
    "content_sha256",
}
RECEIPT_KEYS = {
    "schema", "candidate_commit", "handoff_content_sha256", "review_bundle_sha256",
    "reviewer", "independent", "decision", "attack_classes", "reviewed_artifacts",
    "findings",
}


class ReceiptError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ReceiptError(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def verify(handoff: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
    require(set(handoff) == HANDOFF_KEYS, "handoff field closure")
    require(handoff.get("schema") == "agnxiv.independent-security-review-handoff/1", "handoff schema")
    require(handoff.get("version") == "0.2.0" and handoff.get("pull_request") == 50, "handoff identity")
    body = dict(handoff)
    claimed = body.pop("content_sha256")
    actual = hashlib.sha256(canonical(body)).hexdigest()
    require(claimed == actual and HEX64.fullmatch(claimed) is not None, "handoff digest")
    auth = handoff.get("authorization")
    require(isinstance(auth, dict) and auth.get("release_authorized") is False, "handoff authorization")

    require(set(receipt) == RECEIPT_KEYS, "receipt field closure")
    require(receipt.get("schema") == "agnxiv.independent-security-review-receipt/1", "receipt schema")
    require(receipt.get("candidate_commit") == handoff.get("candidate_commit"), "candidate binding")
    require(receipt.get("handoff_content_sha256") == claimed, "handoff binding")
    bundle = handoff.get("review_bundle")
    require(isinstance(bundle, dict), "review bundle")
    require(receipt.get("review_bundle_sha256") == bundle.get("sha256"), "bundle binding")
    require(isinstance(receipt.get("reviewer"), str) and receipt["reviewer"].strip(), "reviewer")
    require(receipt.get("independent") is True, "independence statement")
    require(receipt.get("decision") in {"approved", "changes_required"}, "decision")
    required = handoff.get("required_attack_classes")
    supplied = receipt.get("attack_classes")
    require(isinstance(required, list) and isinstance(supplied, list), "attack classes")
    require(len(supplied) == len(set(supplied)) and set(supplied) == set(required), "attack-class closure")
    artifacts = receipt.get("reviewed_artifacts")
    allowed = {item.get("path") for item in handoff.get("scope", []) if isinstance(item, dict)}
    require(isinstance(artifacts, list) and artifacts, "reviewed artifacts")
    require(len(artifacts) == len(set(artifacts)) and set(artifacts) <= allowed, "reviewed-artifact closure")
    require(isinstance(receipt.get("findings"), str) and receipt["findings"].strip(), "findings")
    return {
        "schema": "agnxiv.independent-security-review-receipt-decision/1",
        "receipt_structurally_accepted": True,
        "review_decision": receipt["decision"],
        "candidate_commit": handoff["candidate_commit"],
        "release_authorized": False,
        "publication_blockers": [
            "reviewer_identity_and_signature_not_machine_verified",
            "explicit_owner_release_authorization_required",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("handoff", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(json.loads(args.handoff.read_text()), json.loads(args.receipt.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
