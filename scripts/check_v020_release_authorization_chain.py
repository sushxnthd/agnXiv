#!/usr/bin/env python3
"""Independent checker for the frozen release-authorization-chain corpus.

This file intentionally imports no agnxiv production module.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
REVIEW_KEYS = {
    "schema", "receipt_structurally_accepted", "receipt_signature_verified",
    "reviewer_registry_bound", "reviewer_registry_sha256", "reviewer_id",
    "reviewer_key_id", "review_decision", "candidate_commit", "release_authorized",
    "publication_blockers",
}
AUTH_KEYS = {
    "schema", "version", "candidate_commit", "signed_review_decision_sha256",
    "reviewer_registry_sha256", "reviewer_id", "reviewer_key_id", "release_tag",
    "action", "governance_id", "governance_key_id", "authorized_at", "expires_at",
    "signature",
}
BLOCKERS = [
    "reviewer_registry_commitment_governance_not_established",
    "reviewer_real_world_independence_not_established",
    "explicit_owner_release_authorization_required",
]


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def independent_accept(row: dict) -> bool:
    if row.get("family") == "direct-ungoverned-owner":
        return False
    review = row.get("signed_review_decision")
    authorization = row.get("governance_authorization")
    if not isinstance(review, dict) or set(review) != REVIEW_KEYS:
        return False
    if review.get("schema") != "agnxiv.independent-security-review-receipt-decision/2":
        return False
    if not all(
        review.get(field) is True
        for field in (
            "receipt_structurally_accepted",
            "receipt_signature_verified",
            "reviewer_registry_bound",
        )
    ):
        return False
    if (
        review.get("review_decision") != "approved"
        or review.get("release_authorized") is not False
        or review.get("publication_blockers") != BLOCKERS
    ):
        return False
    if not isinstance(review.get("candidate_commit"), str) or not HEX40.fullmatch(
        review["candidate_commit"]
    ):
        return False
    if not isinstance(review.get("reviewer_registry_sha256"), str) or not HEX64.fullmatch(
        review["reviewer_registry_sha256"]
    ):
        return False
    if not isinstance(review.get("reviewer_key_id"), str) or not HEX64.fullmatch(
        review["reviewer_key_id"]
    ):
        return False
    if not isinstance(authorization, dict) or set(authorization) != AUTH_KEYS:
        return False
    expected = {
        "schema": "agnxiv.review-governance-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "signed_review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "reviewer_id": review["reviewer_id"],
        "reviewer_key_id": review["reviewer_key_id"],
        "release_tag": "v0.2.0",
        "action": "accept-review-governance-risk",
        "governance_id": row.get("expected_governance_id"),
        "governance_key_id": row.get("expected_governance_key_id"),
    }
    if any(authorization.get(key) != value for key, value in expected.items()):
        return False
    if not isinstance(expected["governance_key_id"], str) or not HEX64.fullmatch(
        expected["governance_key_id"]
    ):
        return False
    start = parse_time(authorization.get("authorized_at"))
    expiry = parse_time(authorization.get("expires_at"))
    now = parse_time(row.get("evaluation_time_utc"))
    if start is None or expiry is None or now is None or not start <= now < expiry:
        return False
    try:
        key = serialization.load_pem_public_key(
            row["governance_public_key_pem"].encode("ascii")
        )
        if not isinstance(key, Ed25519PublicKey):
            return False
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        if hashlib.sha256(raw).hexdigest() != expected["governance_key_id"]:
            return False
        signature = base64.b64decode(authorization["signature"], validate=True)
        if len(signature) != 64:
            return False
        body = dict(authorization)
        body.pop("signature")
        key.verify(signature, canonical(body))
    except (
        InvalidSignature,
        KeyError,
        TypeError,
        ValueError,
        UnicodeEncodeError,
        base64.binascii.Error,
    ):
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    corpus = json.loads(gzip.decompress(args.corpus.read_bytes()))
    rows = [*corpus["cases"], *corpus["controls"]]
    disagreements = []
    for index, row in enumerate(rows):
        expected = independent_accept(row)
        if bool(row.get("accepted")) != expected:
            disagreements.append(index)
    summary = corpus["summary"]
    status = (
        "passed"
        if not disagreements
        and summary["false_passes"] == 0
        and summary["false_rejects"] == 0
        and len(corpus["cases"]) >= 384
        and len(corpus["controls"]) >= 2
        else "failed"
    )
    result = {
        "schema": "agnxiv.v020-release-authorization-chain-audit/1",
        "status": status,
        "corpus_sha256": hashlib.sha256(args.corpus.read_bytes()).hexdigest(),
        "attack_cases": len(corpus["cases"]),
        "valid_controls": len(corpus["controls"]),
        "checker_disagreements": len(disagreements),
        "disagreement_indices": disagreements,
        "real_release_authorized": False,
        "limitations": [
            "fixture keys and identities do not establish real reviewer independence",
            "workflow secret configuration and key custody were not externally audited",
            "no tag, release, merge, or deployment was authorized",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
