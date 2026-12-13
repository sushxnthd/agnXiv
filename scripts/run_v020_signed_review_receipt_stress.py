#!/usr/bin/env python3
"""Generate and execute the frozen signed-review-receipt adversarial matrix."""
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
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from agnxiv.review import ReceiptError, canonical, verify_signed_review_receipt

ROOT = Path(__file__).resolve().parents[1]
OLD_STRESS = ROOT / "results/v020_security_review_handoff/stress.json.gz"
SCOPE = "v0.2.0-independent-security-review"


def key_fixture(label: str) -> tuple[Ed25519PrivateKey, str, str]:
    private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
    public = private.public_key()
    pem = public.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("ascii")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return private, pem, hashlib.sha256(raw).hexdigest()


def redigest_registry(registry: dict) -> None:
    body = dict(registry)
    body.pop("content_sha256", None)
    registry["content_sha256"] = hashlib.sha256(canonical(body)).hexdigest()


def sign_receipt(receipt: dict, private: Ed25519PrivateKey) -> dict:
    body = copy.deepcopy(receipt)
    body.pop("signature", None)
    body["signature"] = base64.b64encode(private.sign(canonical(body))).decode("ascii")
    return body


def build_fixtures(handoff: dict) -> tuple[dict, dict, dict, dict[str, Ed25519PrivateKey]]:
    alpha_private, alpha_pem, alpha_key = key_fixture("agnxiv-v020-reviewer-alpha")
    beta_private, beta_pem, beta_key = key_fixture("agnxiv-v020-reviewer-beta")
    registry = {
        "schema": "agnxiv.independent-security-reviewer-registry/1",
        "handoff_content_sha256": handoff["content_sha256"],
        "review_scope": SCOPE,
        "reviewers": [
            {
                "reviewer_id": "reviewer.alpha",
                "reviewer": "Independent Reviewer Alpha",
                "key_id": alpha_key,
                "public_key_pem": alpha_pem,
                "status": "active",
            },
            {
                "reviewer_id": "reviewer.beta",
                "reviewer": "Independent Reviewer Beta",
                "key_id": beta_key,
                "public_key_pem": beta_pem,
                "status": "active",
            },
        ],
    }
    redigest_registry(registry)
    old = json.loads(gzip.decompress(OLD_STRESS.read_bytes()))["controls"]
    controls = []
    for source, reviewer_id, reviewer, key_id, private in (
        (old[0]["receipt"], "reviewer.alpha", "Independent Reviewer Alpha", alpha_key, alpha_private),
        (old[1]["receipt"], "reviewer.beta", "Independent Reviewer Beta", beta_key, beta_private),
    ):
        receipt = dict(source)
        receipt.update({
            "schema": "agnxiv.independent-security-review-receipt/2",
            "reviewer": reviewer,
            "reviewer_id": reviewer_id,
            "reviewer_key_id": key_id,
        })
        controls.append(sign_receipt(receipt, private))
    return registry, controls[0], controls[1], {"alpha": alpha_private, "beta": beta_private}


def token(family: str, index: int) -> str:
    return hashlib.sha256(f"{family}:{index}".encode()).hexdigest()


def mutate(
    family: str,
    index: int,
    handoff: dict,
    registry: dict,
    alpha: dict,
    beta: dict,
) -> tuple[dict, dict, dict]:
    h = copy.deepcopy(handoff)
    g = copy.deepcopy(registry)
    r = copy.deepcopy(alpha)
    value = token(family, index)
    if family == "candidate-substitution":
        r["candidate_commit"] = value[:40]
    elif family == "handoff-substitution":
        r["handoff_content_sha256"] = value
    elif family == "bundle-substitution":
        r["review_bundle_sha256"] = value
    elif family == "registry-digest":
        g["content_sha256"] = value
    elif family == "registry-handoff-binding":
        g["handoff_content_sha256"] = value
        redigest_registry(g)
    elif family == "registry-schema":
        g["schema"] = "agnxiv.independent-security-reviewer-registry/2"
        redigest_registry(g)
    elif family == "registry-field-injection":
        g["release_authorized"] = True
    elif family == "reviewer-id-substitution":
        r["reviewer_id"] = "reviewer.beta"
    elif family == "reviewer-name-substitution":
        r["reviewer"] = "Substituted Reviewer"
    elif family == "reviewer-key-id-substitution":
        r["reviewer_key_id"] = value
    elif family == "reviewer-revoked":
        g["reviewers"][0]["status"] = "revoked"
        redigest_registry(g)
    elif family == "review-scope-substitution":
        g["review_scope"] = "different-review-scope"
        redigest_registry(g)
    elif family == "public-key-substitution":
        g["reviewers"][0]["public_key_pem"] = g["reviewers"][1]["public_key_pem"]
        redigest_registry(g)
    elif family == "malformed-public-key":
        g["reviewers"][0]["public_key_pem"] = "not-a-pem"
        redigest_registry(g)
    elif family == "non-ed25519-public-key":
        xkey = X25519PrivateKey.from_private_bytes(hashlib.sha256(value.encode()).digest()).public_key()
        pem = xkey.public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("ascii")
        raw = xkey.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        g["reviewers"][0]["public_key_pem"] = pem
        g["reviewers"][0]["key_id"] = hashlib.sha256(raw).hexdigest()
        r["reviewer_key_id"] = g["reviewers"][0]["key_id"]
        redigest_registry(g)
    elif family == "public-key-id-drift":
        g["reviewers"][0]["key_id"] = value
        redigest_registry(g)
    elif family == "signed-body-mutation":
        r["findings"] += value[:8]
    elif family == "signature-removal":
        r.pop("signature")
    elif family == "signature-truncation":
        r["signature"] = base64.b64encode(b"x" * 63).decode("ascii")
    elif family == "signature-malformed-base64":
        r["signature"] = "%%%"
    elif family == "signature-random-replacement":
        r["signature"] = base64.b64encode(bytes.fromhex(value) * 2).decode("ascii")
    elif family == "cross-reviewer-replay":
        r["reviewer_id"] = beta["reviewer_id"]
        r["reviewer"] = beta["reviewer"]
        r["reviewer_key_id"] = beta["reviewer_key_id"]
    elif family == "duplicate-reviewer-id":
        duplicate = copy.deepcopy(g["reviewers"][1])
        duplicate["reviewer_id"] = g["reviewers"][0]["reviewer_id"]
        g["reviewers"].append(duplicate)
        redigest_registry(g)
    elif family == "duplicate-key-id":
        duplicate = copy.deepcopy(g["reviewers"][0])
        duplicate["reviewer_id"] = "reviewer.duplicate"
        duplicate["reviewer"] = "Duplicate Key Reviewer"
        g["reviewers"].append(duplicate)
        redigest_registry(g)
    elif family == "unsigned-downgrade":
        r = {key: alpha[key] for key in alpha if key not in {"reviewer_id", "reviewer_key_id", "signature"}}
        r["schema"] = "agnxiv.independent-security-review-receipt/1"
    elif family == "authorization-injection":
        r["release_authorized"] = True
    elif family == "reviewed-artifact-traversal":
        r["reviewed_artifacts"] = ["../SECURITY.md"]
    elif family == "attack-class-removal":
        r["attack_classes"] = r["attack_classes"][:-1]
    elif family == "blank-findings":
        r["findings"] = ""
    elif family == "independence-false":
        r["independent"] = False
    elif family == "decision-substitution":
        r["decision"] = "release"
    elif family == "receipt-schema":
        r["schema"] = "agnxiv.independent-security-review-receipt/3"
    else:
        raise ValueError(family)
    return h, g, r


FAMILIES = (
    "candidate-substitution", "handoff-substitution", "bundle-substitution",
    "registry-digest", "registry-handoff-binding", "registry-schema",
    "registry-field-injection", "reviewer-id-substitution",
    "reviewer-name-substitution", "reviewer-key-id-substitution",
    "reviewer-revoked", "review-scope-substitution", "public-key-substitution",
    "malformed-public-key", "non-ed25519-public-key", "public-key-id-drift",
    "signed-body-mutation", "signature-removal", "signature-truncation",
    "signature-malformed-base64", "signature-random-replacement",
    "cross-reviewer-replay", "duplicate-reviewer-id", "duplicate-key-id",
    "unsigned-downgrade", "authorization-injection", "reviewed-artifact-traversal",
    "attack-class-removal", "blank-findings", "independence-false",
    "decision-substitution", "receipt-schema",
)


def evaluate(handoff: dict, receipt: dict, registry: dict) -> tuple[bool, dict | None, str | None]:
    try:
        return True, verify_signed_review_receipt(
            handoff, receipt, registry, registry.get("content_sha256", "")
        ), None
    except ReceiptError as exc:
        return False, None, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    handoff = json.loads(args.handoff.read_text())
    registry, alpha, beta, _ = build_fixtures(handoff)
    controls = []
    for name, receipt in (("approved-alpha", alpha), ("changes-required-beta", beta)):
        accepted, decision, error = evaluate(handoff, receipt, registry)
        controls.append({
            "name": name, "handoff": handoff, "registry": registry, "receipt": receipt,
            "accepted": accepted, "decision": decision, "error": error,
        })
    cases = []
    for family in FAMILIES:
        for index in range(32):
            mutated_handoff, mutated_registry, mutated_receipt = mutate(
                family, index, handoff, registry, alpha, beta
            )
            accepted, decision, error = evaluate(
                mutated_handoff, mutated_receipt, mutated_registry
            )
            cases.append({
                "family": family, "index": index, "handoff": mutated_handoff,
                "registry": mutated_registry, "receipt": mutated_receipt,
                "accepted": accepted, "decision": decision, "error": error,
            })
    sealed_specs = (
        ("valid-second-reviewer", handoff, registry, beta),
        ("cross-reviewer-replay", *mutate("cross-reviewer-replay", 31, handoff, registry, alpha, beta)),
        ("revoked-after-signing", *mutate("reviewer-revoked", 31, handoff, registry, alpha, beta)),
        ("one-byte-findings-change", *mutate("signed-body-mutation", 31, handoff, registry, alpha, beta)),
        ("duplicate-key-id", *mutate("duplicate-key-id", 31, handoff, registry, alpha, beta)),
    )
    sealed = []
    for name, sealed_handoff, sealed_registry, sealed_receipt in sealed_specs:
        accepted, decision, error = evaluate(sealed_handoff, sealed_receipt, sealed_registry)
        sealed.append({"name": name, "accepted": accepted, "decision": decision, "error": error})
    false_passes = sum(case["accepted"] for case in cases)
    false_rejects = sum(not control["accepted"] for control in controls)
    result = {
        "schema": "agnxiv.v020-signed-review-receipt-stress/1",
        "status": "passed" if false_passes == 0 and false_rejects == 0 else "failed",
        "families": list(FAMILIES),
        "cases": cases,
        "controls": controls,
        "sealed": sealed,
        "summary": {
            "attack_cases": len(cases), "families": len(FAMILIES),
            "cases_per_family": 32, "false_passes": false_passes,
            "valid_controls": len(controls), "false_rejects": false_rejects,
            "release_authorized_controls": sum(
                bool(control["decision"] and control["decision"]["release_authorized"])
                for control in controls
            ),
        },
    }
    payload = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with (
        args.output.open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0, compresslevel=9) as stream,
    ):
        stream.write(payload)
    print(json.dumps({"status": result["status"], **result["summary"]}, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
