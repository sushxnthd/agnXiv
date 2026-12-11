#!/usr/bin/env python3
"""Independent zero-production-import check of registry trust-anchor evidence."""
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


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def accepts(row: dict) -> bool:
    try:
        registry = row["registry"]
        expected = row["expected_registry_sha256"]
        if not isinstance(expected, str) or HEX64.fullmatch(expected) is None:
            return False
        body = dict(registry)
        claimed = body.pop("content_sha256")
        if claimed != expected or hashlib.sha256(canonical(body)).hexdigest() != claimed:
            return False
        handoff = row["handoff"]
        if registry["handoff_content_sha256"] != handoff["content_sha256"]:
            return False
        receipt = row["receipt"]
        if receipt["candidate_commit"] != handoff["candidate_commit"]:
            return False
        if receipt["handoff_content_sha256"] != handoff["content_sha256"]:
            return False
        reviewer = next(
            item for item in registry["reviewers"]
            if item["reviewer_id"] == receipt["reviewer_id"]
        )
        if reviewer["status"] != "active":
            return False
        if reviewer["reviewer"] != receipt["reviewer"]:
            return False
        if reviewer["key_id"] != receipt["reviewer_key_id"]:
            return False
        key = serialization.load_pem_public_key(reviewer["public_key_pem"].encode())
        if not isinstance(key, Ed25519PublicKey):
            return False
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        if hashlib.sha256(raw).hexdigest() != reviewer["key_id"]:
            return False
        signed = dict(receipt)
        signature = base64.b64decode(signed.pop("signature"), validate=True)
        key.verify(signature, canonical(signed))
        return True
    except Exception:  # noqa: BLE001 - malformed adversarial inputs must fail closed
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stress", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    corpus = json.loads(gzip.decompress(args.stress.read_bytes()))
    disagreements = sum(
        accepts(row) != bool(row["accepted"])
        for row in corpus["cases"] + corpus["controls"]
    )
    accepted_attacks = sum(accepts(row) for row in corpus["cases"])
    accepted_controls = sum(accepts(row) for row in corpus["controls"])
    result = {
        "schema": "agnxiv.v020-review-registry-trust-anchor-audit/1",
        "status": "passed" if (
            disagreements == 0 and accepted_attacks == 0 and accepted_controls == 2
        ) else "failed",
        "primary_imported": False,
        "cases_checked": len(corpus["cases"]),
        "accepted_attacks": accepted_attacks,
        "accepted_controls": accepted_controls,
        "checker_disagreements": disagreements,
        "release_authorized": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
