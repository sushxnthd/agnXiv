#!/usr/bin/env python3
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

from agnxiv.review import ReceiptError, canonical, verify_owner_release_authorization

PROTOCOL_COMMIT = "f939ed81c65e5a08c57e5e4c5137ebdd303ee9a1"
EVALUATION_TIME = "2026-12-11T09:30:00Z"


def key_fixture(label: str) -> tuple[Ed25519PrivateKey, str, str]:
    private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
    public = private.public_key()
    pem = public.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    raw = public.public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    return private, pem, hashlib.sha256(raw).hexdigest()


def review_fixture() -> dict:
    return {
        "schema": "agnxiv.independent-security-review-receipt-decision/2",
        "receipt_structurally_accepted": True,
        "receipt_signature_verified": True,
        "reviewer_registry_bound": True,
        "reviewer_registry_sha256": "b" * 64,
        "reviewer_id": "reviewer.alpha",
        "reviewer_key_id": "c" * 64,
        "review_decision": "approved",
        "candidate_commit": "a" * 40,
        "release_authorized": False,
        "publication_blockers": ["explicit_owner_release_authorization_required"],
    }


def authorization_fixture(review: dict, owner_id: str, key_id: str) -> dict:
    return {
        "schema": "agnxiv.owner-release-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "release_tag": "v0.2.0",
        "action": "authorize-public-release",
        "owner_id": owner_id,
        "owner_key_id": key_id,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
        "signature": "",
    }


def sign(authorization: dict, private: Ed25519PrivateKey) -> None:
    body = copy.deepcopy(authorization)
    body.pop("signature", None)
    authorization["signature"] = base64.b64encode(private.sign(canonical(body))).decode("ascii")


def evaluate(
    review: dict,
    authorization: dict,
    pem: str,
    expected_key: str,
    expected_owner: str,
    evaluation_time: str = EVALUATION_TIME,
) -> tuple[bool, dict | None, str | None]:
    try:
        decision = verify_owner_release_authorization(
            review,
            authorization,
            pem,
            expected_key,
            expected_owner,
            evaluation_time,
        )
        return True, decision, None
    except ReceiptError as exc:
        return False, None, str(exc)


def build_case(family: str, index: int) -> dict:
    trusted_private, trusted_pem, trusted_key = key_fixture("agnxiv-owner-trusted")
    attacker_private, attacker_pem, attacker_key = key_fixture(f"agnxiv-owner-attacker-{index}")
    review = review_fixture()
    authorization = authorization_fixture(review, "owner.sushanth", trusted_key)
    pem = trusted_pem
    expected_key = trusted_key
    expected_owner = "owner.sushanth"
    signing_key = trusted_private

    if family == "coherent-owner-key-substitution":
        authorization["owner_key_id"] = attacker_key
        pem = attacker_pem
        signing_key = attacker_private
    elif family == "expected-key-substitution":
        expected_key = attacker_key
    elif family == "owner-identity-substitution":
        authorization["owner_id"] = f"owner.attacker.{index:02d}"
    elif family == "candidate-commit-substitution":
        authorization["candidate_commit"] = hashlib.sha1(f"candidate-{index}".encode()).hexdigest()
    elif family == "review-decision-substitution":
        authorization["review_decision_sha256"] = hashlib.sha256(
            f"review-{index}".encode()
        ).hexdigest()
    elif family == "reviewer-registry-substitution":
        authorization["reviewer_registry_sha256"] = hashlib.sha256(
            f"registry-{index}".encode()
        ).hexdigest()
    elif family == "release-contract-substitution":
        field, value = (
            ("version", "0.2.1"),
            ("release_tag", "v0.2.1"),
            ("action", "authorize-draft-release"),
        )[index % 3]
        authorization[field] = value
    elif family == "expired-authorization":
        authorization["authorized_at"] = "2026-12-10T08:00:00Z"
        authorization["expires_at"] = "2026-12-11T09:29:59Z"
    elif family == "future-authorization":
        authorization["authorized_at"] = "2026-12-11T09:30:01Z"
        authorization["expires_at"] = "2026-12-12T09:30:01Z"
    elif family == "review-decision-downgrade":
        review["review_decision"] = "changes_required"
        authorization["review_decision_sha256"] = hashlib.sha256(canonical(review)).hexdigest()
    elif family == "review-verification-flag-removal":
        field = (
            "receipt_structurally_accepted",
            "receipt_signature_verified",
            "reviewer_registry_bound",
        )[index % 3]
        review[field] = False
        authorization["review_decision_sha256"] = hashlib.sha256(canonical(review)).hexdigest()
    elif family == "signature-body-mutation":
        sign(authorization, signing_key)
        authorization["expires_at"] = "2026-12-13T09:00:00Z"
        signing_key = None
    else:
        raise ValueError(family)

    if signing_key is not None:
        sign(authorization, signing_key)
    accepted, decision, error = evaluate(
        review, authorization, pem, expected_key, expected_owner
    )
    return {
        "family": family,
        "index": index,
        "review_decision": review,
        "authorization": authorization,
        "owner_public_key_pem": pem,
        "expected_owner_key_id": expected_key,
        "expected_owner_id": expected_owner,
        "evaluation_time_utc": EVALUATION_TIME,
        "accepted": accepted,
        "decision": decision,
        "error": error,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    families = [
        "coherent-owner-key-substitution",
        "expected-key-substitution",
        "owner-identity-substitution",
        "candidate-commit-substitution",
        "review-decision-substitution",
        "reviewer-registry-substitution",
        "release-contract-substitution",
        "expired-authorization",
        "future-authorization",
        "review-decision-downgrade",
        "review-verification-flag-removal",
        "signature-body-mutation",
    ]
    cases = [build_case(family, index) for family in families for index in range(32)]
    private, pem, key_id = key_fixture("agnxiv-owner-trusted")
    review = review_fixture()
    authorization = authorization_fixture(review, "owner.sushanth", key_id)
    sign(authorization, private)
    controls = []
    for name, evaluation_time in (
        ("early-valid-window", "2026-12-11T09:00:00Z"),
        ("late-valid-window", "2026-12-12T08:59:59Z"),
    ):
        accepted, decision, error = evaluate(
            review, authorization, pem, key_id, "owner.sushanth", evaluation_time
        )
        controls.append(
            {
                "name": name,
                "review_decision": review,
                "authorization": authorization,
                "owner_public_key_pem": pem,
                "expected_owner_key_id": key_id,
                "expected_owner_id": "owner.sushanth",
                "evaluation_time_utc": evaluation_time,
                "accepted": accepted,
                "decision": decision,
                "error": error,
            }
        )
    false_passes = sum(row["accepted"] for row in cases)
    false_rejects = sum(not row["accepted"] for row in controls)
    status = "passed" if false_passes == false_rejects == 0 else "failed"
    result = {
        "schema": "agnxiv.v020-owner-release-authorization-stress/1",
        "protocol_commit": PROTOCOL_COMMIT,
        "status": status,
        "families": families,
        "cases": cases,
        "controls": controls,
        "summary": {
            "attack_cases": len(cases),
            "false_passes": false_passes,
            "valid_controls": len(controls),
            "false_rejects": false_rejects,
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
