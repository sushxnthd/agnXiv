#!/usr/bin/env python3
"""Independent zero-production-import audit of owner authorization evidence."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
OWNER_ID = re.compile(r"[a-z0-9][a-z0-9._-]{2,63}\Z")
REVIEW_KEYS = {
    "schema",
    "receipt_structurally_accepted",
    "receipt_signature_verified",
    "reviewer_registry_bound",
    "reviewer_registry_sha256",
    "reviewer_id",
    "reviewer_key_id",
    "review_decision",
    "candidate_commit",
    "release_authorized",
    "publication_blockers",
}
AUTHORIZATION_KEYS = {
    "schema",
    "version",
    "candidate_commit",
    "review_decision_sha256",
    "reviewer_registry_sha256",
    "release_tag",
    "action",
    "owner_id",
    "owner_key_id",
    "authorized_at",
    "expires_at",
    "signature",
}


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def utc(value: object) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() != UTC.utcoffset(parsed):
        raise ValueError("UTC timestamp")
    return parsed


def accepts(row: dict) -> bool:
    try:
        review = row["review_decision"]
        authorization = row["authorization"]
        if set(review) != REVIEW_KEYS or set(authorization) != AUTHORIZATION_KEYS:
            return False
        if review["schema"] != "agnxiv.independent-security-review-receipt-decision/2":
            return False
        if not all(
            review[field] is True
            for field in (
                "receipt_structurally_accepted",
                "receipt_signature_verified",
                "reviewer_registry_bound",
            )
        ):
            return False
        if review["review_decision"] != "approved" or review["release_authorized"] is not False:
            return False
        if review["publication_blockers"] != ["explicit_owner_release_authorization_required"]:
            return False
        if not isinstance(review["reviewer_id"], str) or OWNER_ID.fullmatch(
            review["reviewer_id"]
        ) is None:
            return False
        if not isinstance(review["reviewer_key_id"], str) or HEX64.fullmatch(
            review["reviewer_key_id"]
        ) is None:
            return False
        if not isinstance(review["candidate_commit"], str) or HEX40.fullmatch(
            review["candidate_commit"]
        ) is None:
            return False
        if not isinstance(review["reviewer_registry_sha256"], str) or HEX64.fullmatch(
            review["reviewer_registry_sha256"]
        ) is None:
            return False
        if authorization["schema"] != "agnxiv.owner-release-authorization/1":
            return False
        if (
            authorization["version"] != "0.2.0"
            or authorization["release_tag"] != "v0.2.0"
            or authorization["action"] != "authorize-public-release"
        ):
            return False
        if authorization["candidate_commit"] != review["candidate_commit"]:
            return False
        if authorization["reviewer_registry_sha256"] != review["reviewer_registry_sha256"]:
            return False
        if authorization["review_decision_sha256"] != hashlib.sha256(canonical(review)).hexdigest():
            return False
        expected_key = row["expected_owner_key_id"]
        expected_owner = row["expected_owner_id"]
        if not isinstance(expected_key, str) or HEX64.fullmatch(expected_key) is None:
            return False
        if not isinstance(expected_owner, str) or OWNER_ID.fullmatch(expected_owner) is None:
            return False
        if authorization["owner_id"] != expected_owner:
            return False
        key = serialization.load_pem_public_key(row["owner_public_key_pem"].encode("ascii"))
        if not isinstance(key, Ed25519PublicKey):
            return False
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        key_id = hashlib.sha256(raw).hexdigest()
        if key_id != expected_key or authorization["owner_key_id"] != key_id:
            return False
        authorized_at = utc(authorization["authorized_at"])
        expires_at = utc(authorization["expires_at"])
        evaluation_time = utc(row["evaluation_time_utc"])
        if not authorized_at < expires_at or not authorized_at <= evaluation_time < expires_at:
            return False
        unsigned = dict(authorization)
        signature = base64.b64decode(unsigned.pop("signature"), validate=True)
        if len(signature) != 64:
            return False
        key.verify(signature, canonical(unsigned))
        return True
    except Exception:  # noqa: BLE001 - adversarial inputs must fail closed
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stress", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    corpus = json.loads(gzip.decompress(args.stress.read_bytes()))
    rows = corpus["cases"] + corpus["controls"]
    classifications = [accepts(row) for row in rows]
    disagreements = sum(
        observed != bool(row["accepted"])
        for observed, row in zip(classifications, rows, strict=True)
    )
    attack_count = len(corpus["cases"])
    accepted_attacks = sum(classifications[:attack_count])
    accepted_controls = sum(classifications[attack_count:])
    passed = (
        attack_count == 384
        and len(corpus["controls"]) == 2
        and accepted_attacks == 0
        and accepted_controls == 2
        and disagreements == 0
    )
    result = {
        "schema": "agnxiv.v020-owner-release-authorization-audit/1",
        "status": "passed" if passed else "failed",
        "primary_imported": False,
        "attack_cases_checked": attack_count,
        "accepted_attacks": accepted_attacks,
        "valid_controls_checked": len(corpus["controls"]),
        "accepted_controls": accepted_controls,
        "checker_disagreements": disagreements,
        "fixture_authorization_only": True,
        "real_release_authorized": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
