#!/usr/bin/env python3
"""Zero-primary-import audit of the signed review-receipt stress corpus."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HANDOFF_KEYS = {
    "schema", "version", "candidate_commit", "pull_request", "review_bundle",
    "scope", "required_attack_classes", "residual_risk_questions", "authorization",
    "content_sha256",
}
BASE_KEYS = {
    "schema", "candidate_commit", "handoff_content_sha256", "review_bundle_sha256",
    "reviewer", "independent", "decision", "attack_classes", "reviewed_artifacts",
    "findings",
}
RECEIPT_KEYS = BASE_KEYS | {"reviewer_id", "reviewer_key_id", "signature"}
REGISTRY_KEYS = {
    "schema", "handoff_content_sha256", "review_scope", "reviewers", "content_sha256",
}
REVIEWER_KEYS = {"reviewer_id", "reviewer", "key_id", "public_key_pem", "status"}
REVIEWER_ID = re.compile(r"[a-z0-9][a-z0-9._-]{2,63}\Z")


class Rejected(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise Rejected(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def authenticate(handoff: dict, receipt: dict, registry: dict) -> dict:
    require(set(handoff) == HANDOFF_KEYS, "handoff closure")
    require(handoff["schema"] == "agnxiv.independent-security-review-handoff/1", "handoff schema")
    hbody = dict(handoff)
    hdigest = hbody.pop("content_sha256")
    require(HEX64.fullmatch(hdigest) is not None, "handoff digest syntax")
    require(hashlib.sha256(canonical(hbody)).hexdigest() == hdigest, "handoff digest")
    require(handoff["authorization"].get("release_authorized") is False, "handoff auth")

    require(set(registry) == REGISTRY_KEYS, "registry closure")
    require(registry["schema"] == "agnxiv.independent-security-reviewer-registry/1", "registry schema")
    gbody = dict(registry)
    gdigest = gbody.pop("content_sha256")
    require(isinstance(gdigest, str) and HEX64.fullmatch(gdigest) is not None, "registry digest syntax")
    require(hashlib.sha256(canonical(gbody)).hexdigest() == gdigest, "registry digest")
    require(registry["handoff_content_sha256"] == hdigest, "registry handoff")
    require(registry["review_scope"] == "v0.2.0-independent-security-review", "scope")
    require(isinstance(registry["reviewers"], list) and registry["reviewers"], "reviewers")
    reviewers = {}
    key_ids = set()
    for item in registry["reviewers"]:
        require(isinstance(item, dict) and set(item) == REVIEWER_KEYS, "reviewer closure")
        reviewer_id = item["reviewer_id"]
        require(isinstance(reviewer_id, str) and REVIEWER_ID.fullmatch(reviewer_id), "reviewer id")
        require(isinstance(item["reviewer"], str) and item["reviewer"].strip() == item["reviewer"] and item["reviewer"], "reviewer name")
        require(item["status"] in {"active", "revoked"}, "status")
        require(isinstance(item["key_id"], str) and HEX64.fullmatch(item["key_id"]), "key id")
        try:
            key = serialization.load_pem_public_key(item["public_key_pem"].encode("ascii"))
        except Exception as exc:
            raise Rejected("public key") from exc
        require(isinstance(key, Ed25519PublicKey), "key type")
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        require(hashlib.sha256(raw).hexdigest() == item["key_id"], "computed key id")
        require(reviewer_id not in reviewers, "duplicate reviewer id")
        require(item["key_id"] not in key_ids, "duplicate key id")
        reviewers[reviewer_id] = (item, key)
        key_ids.add(item["key_id"])

    require(set(receipt) == RECEIPT_KEYS, "receipt closure")
    require(receipt["schema"] == "agnxiv.independent-security-review-receipt/2", "receipt schema")
    require(receipt["candidate_commit"] == handoff["candidate_commit"], "candidate")
    require(receipt["handoff_content_sha256"] == hdigest, "receipt handoff")
    require(receipt["review_bundle_sha256"] == handoff["review_bundle"]["sha256"], "bundle")
    require(receipt["independent"] is True, "independence")
    require(receipt["decision"] in {"approved", "changes_required"}, "decision")
    required = handoff["required_attack_classes"]
    supplied = receipt["attack_classes"]
    require(isinstance(supplied, list) and len(supplied) == len(set(supplied)) and set(supplied) == set(required), "attacks")
    allowed = {item["path"] for item in handoff["scope"]}
    artifacts = receipt["reviewed_artifacts"]
    require(isinstance(artifacts, list) and artifacts and len(artifacts) == len(set(artifacts)) and set(artifacts) <= allowed, "artifacts")
    require(isinstance(receipt["findings"], str) and receipt["findings"].strip(), "findings")
    reviewer_id = receipt["reviewer_id"]
    require(reviewer_id in reviewers, "registered reviewer")
    reviewer, key = reviewers[reviewer_id]
    require(reviewer["status"] == "active", "active reviewer")
    require(receipt["reviewer"] == reviewer["reviewer"], "reviewer name binding")
    require(receipt["reviewer_key_id"] == reviewer["key_id"], "reviewer key binding")
    try:
        signature = base64.b64decode(receipt["signature"], validate=True)
    except Exception as exc:
        raise Rejected("signature encoding") from exc
    require(len(signature) == 64, "signature length")
    body = dict(receipt)
    body.pop("signature")
    try:
        key.verify(signature, canonical(body))
    except Exception as exc:
        raise Rejected("signature") from exc
    return {
        "receipt_signature_verified": True,
        "reviewer_id": reviewer_id,
        "review_decision": receipt["decision"],
        "release_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stress", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    corpus = json.loads(gzip.decompress(args.stress.read_bytes()))
    disagreements = 0
    accepted_attacks = 0
    accepted_controls = 0
    signature_checks = 0
    registry_key_checks = 0
    for expected, rows in ((False, corpus["cases"]), (True, corpus["controls"])):
        for row in rows:
            try:
                decision = authenticate(row["handoff"], row["receipt"], row["registry"])
                accepted = True
                signature_checks += 1
                registry_key_checks += len(row["registry"]["reviewers"])
                require(decision["release_authorized"] is False, "release authorization")
            except Rejected:
                accepted = False
            if accepted != bool(row["accepted"]):
                disagreements += 1
            if accepted and not expected:
                accepted_attacks += 1
            if accepted and expected:
                accepted_controls += 1
    result = {
        "schema": "agnxiv.v020-signed-review-receipt-stress-audit/1",
        "status": "passed" if disagreements == 0 and accepted_attacks == 0 and accepted_controls == 2 else "failed",
        "primary_imported": False,
        "cases_checked": len(corpus["cases"]),
        "families_checked": len(corpus["families"]),
        "accepted_attacks": accepted_attacks,
        "accepted_controls": accepted_controls,
        "checker_disagreements": disagreements,
        "successful_signature_checks": signature_checks,
        "successful_registry_key_checks": registry_key_checks,
        "release_authorized": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
