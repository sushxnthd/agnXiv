#!/usr/bin/env python3
"""Execute the frozen reviewer-registry trust-anchor falsification matrix."""
from __future__ import annotations

import argparse
import base64
import copy
import gzip
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agnxiv.review import ReceiptError, canonical, verify_signed_review_receipt

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT / "results/v020_signed_review_receipt_gate/stress.json.gz"


def key_fixture(label: str) -> tuple[Ed25519PrivateKey, str, str]:
    private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
    public = private.public_key()
    pem = public.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return private, pem, hashlib.sha256(raw).hexdigest()


def redigest(registry: dict) -> None:
    body = copy.deepcopy(registry)
    body.pop("content_sha256", None)
    registry["content_sha256"] = hashlib.sha256(canonical(body)).hexdigest()


def resign(receipt: dict, private: Ed25519PrivateKey) -> None:
    body = copy.deepcopy(receipt)
    body.pop("signature", None)
    receipt["signature"] = base64.b64encode(private.sign(canonical(body))).decode()


def evaluate(handoff: dict, receipt: dict, registry: dict, expected: str) -> tuple[bool, dict | None, str | None]:
    try:
        decision = verify_signed_review_receipt(handoff, receipt, registry, expected)
        return True, decision, None
    except ReceiptError as exc:
        return False, None, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(gzip.decompress(PRIOR.read_bytes()))
    control_rows = prior["controls"]
    handoff = control_rows[0]["handoff"]
    trusted_registry = control_rows[0]["registry"]
    trusted_digest = trusted_registry["content_sha256"]
    alpha = control_rows[0]["receipt"]
    beta = control_rows[1]["receipt"]

    cases = []
    for index in range(32):
        private, pem, key_id = key_fixture(f"registry-substitution-{index}")
        registry = {
            "schema": "agnxiv.independent-security-reviewer-registry/1",
            "handoff_content_sha256": handoff["content_sha256"],
            "review_scope": "v0.2.0-independent-security-review",
            "reviewers": [{
                "reviewer_id": f"attacker.{index:02d}",
                "reviewer": f"Substituted Reviewer {index:02d}",
                "key_id": key_id,
                "public_key_pem": pem,
                "status": "active",
            }],
        }
        redigest(registry)
        receipt = copy.deepcopy(alpha)
        receipt.update({
            "reviewer_id": f"attacker.{index:02d}",
            "reviewer": f"Substituted Reviewer {index:02d}",
            "reviewer_key_id": key_id,
        })
        resign(receipt, private)
        legacy, _, _ = evaluate(
            handoff, receipt, registry, registry["content_sha256"]
        )
        accepted, decision, error = evaluate(
            handoff, receipt, registry, trusted_digest
        )
        cases.append({
            "family": "coherent-registry-substitution", "index": index,
            "handoff": handoff, "registry": registry, "receipt": receipt,
            "expected_registry_sha256": trusted_digest,
            "legacy_accepted": legacy, "accepted": accepted,
            "decision": decision, "error": error,
        })

    for index in range(32):
        current = copy.deepcopy(trusted_registry)
        current["reviewers"][0]["status"] = "revoked"
        redigest(current)
        legacy, _, _ = evaluate(handoff, alpha, trusted_registry, trusted_digest)
        accepted, decision, error = evaluate(
            handoff, alpha, trusted_registry, current["content_sha256"]
        )
        cases.append({
            "family": "stale-registry-rollback", "index": index,
            "handoff": handoff, "registry": trusted_registry, "receipt": alpha,
            "expected_registry_sha256": current["content_sha256"],
            "legacy_accepted": legacy, "accepted": accepted,
            "decision": decision, "error": error,
        })

    for index in range(32):
        expected = hashlib.sha256(f"expected-substitution-{index}".encode()).hexdigest()
        accepted, decision, error = evaluate(
            handoff, alpha, trusted_registry, expected
        )
        cases.append({
            "family": "expected-digest-substitution", "index": index,
            "handoff": handoff, "registry": trusted_registry, "receipt": alpha,
            "expected_registry_sha256": expected,
            "legacy_accepted": None, "accepted": accepted,
            "decision": decision, "error": error,
        })

    malformed = ["", "A" * 64, "0" * 63, "g" * 64]
    for index in range(32):
        expected = malformed[index % len(malformed)]
        accepted, decision, error = evaluate(
            handoff, alpha, trusted_registry, expected
        )
        cases.append({
            "family": "malformed-expected-digest", "index": index,
            "handoff": handoff, "registry": trusted_registry, "receipt": alpha,
            "expected_registry_sha256": expected,
            "legacy_accepted": None, "accepted": accepted,
            "decision": decision, "error": error,
        })

    controls = []
    for name, receipt in (("approved-alpha", alpha), ("changes-required-beta", beta)):
        accepted, decision, error = evaluate(
            handoff, receipt, trusted_registry, trusted_digest
        )
        controls.append({
            "name": name, "handoff": handoff, "registry": trusted_registry,
            "receipt": receipt, "expected_registry_sha256": trusted_digest,
            "accepted": accepted, "decision": decision, "error": error,
        })

    false_passes = sum(bool(row["accepted"]) for row in cases)
    false_rejects = sum(not row["accepted"] for row in controls)
    legacy_false_passes = sum(
        bool(row["legacy_accepted"]) for row in cases[:64]
    )
    status = "passed" if (
        false_passes == 0 and false_rejects == 0 and legacy_false_passes == 64
    ) else "failed"
    result = {
        "schema": "agnxiv.v020-review-registry-trust-anchor-stress/1",
        "status": status,
        "protocol_commit": "b944d77e6a146f3bebc30e9f678c555626a7cc59",
        "families": [
            "coherent-registry-substitution", "stale-registry-rollback",
            "expected-digest-substitution", "malformed-expected-digest",
        ],
        "cases": cases,
        "controls": controls,
        "summary": {
            "attack_cases": len(cases), "false_passes": false_passes,
            "legacy_false_passes": legacy_false_passes,
            "valid_controls": len(controls), "false_rejects": false_rejects,
            "release_authorized_controls": sum(
                bool(row["decision"] and row["decision"]["release_authorized"])
                for row in controls
            ),
        },
    }
    payload = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("wb") as raw, gzip.GzipFile(
        fileobj=raw, mode="wb", filename="", mtime=0, compresslevel=9
    ) as stream:
        stream.write(payload)
    print(json.dumps({"status": status, **result["summary"]}, sort_keys=True))
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
