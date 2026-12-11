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

from agnxiv.review import (
    ReceiptError,
    canonical,
    verify_owner_release_authorization,
    verify_review_governance_authorization,
)

PROTOCOL_COMMIT = "c489f2dec3e41cc86c2c3ed25ee8f98021653f55"
EVALUATION_TIME = "2026-12-11T09:30:00Z"


def key_fixture(label: str) -> tuple[Ed25519PrivateKey, str, str]:
    private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
    public = private.public_key()
    pem = public.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return private, pem, hashlib.sha256(raw).hexdigest()


def signed_review_fixture() -> dict:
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
        "publication_blockers": [
            "reviewer_registry_commitment_governance_not_established",
            "reviewer_real_world_independence_not_established",
            "explicit_owner_release_authorization_required",
        ],
    }


def authorization_fixture(review: dict, governance_id: str, key_id: str) -> dict:
    return {
        "schema": "agnxiv.review-governance-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "signed_review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "reviewer_id": review["reviewer_id"],
        "reviewer_key_id": review["reviewer_key_id"],
        "release_tag": "v0.2.0",
        "action": "accept-review-governance-risk",
        "governance_id": governance_id,
        "governance_key_id": key_id,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
        "signature": "",
    }


def sign(value: dict, private: Ed25519PrivateKey) -> None:
    body = copy.deepcopy(value)
    body.pop("signature", None)
    value["signature"] = base64.b64encode(private.sign(canonical(body))).decode("ascii")


def evaluate_governance(
    review: dict,
    authorization: dict,
    pem: str,
    expected_key: str,
    expected_id: str,
    evaluation_time: str = EVALUATION_TIME,
) -> tuple[bool, dict | None, str | None]:
    try:
        decision = verify_review_governance_authorization(
            review, authorization, pem, expected_key, expected_id, evaluation_time
        )
        return True, decision, None
    except ReceiptError as exc:
        return False, None, str(exc)


def evaluate_direct_owner(review: dict) -> tuple[bool, dict | None, str | None]:
    owner_private, owner_pem, owner_key = key_fixture("chain-stress-owner")
    authorization = {
        "schema": "agnxiv.owner-release-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "release_tag": "v0.2.0",
        "action": "authorize-public-release",
        "owner_id": "owner.sushanth",
        "owner_key_id": owner_key,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
        "signature": "",
    }
    sign(authorization, owner_private)
    try:
        decision = verify_owner_release_authorization(
            review,
            authorization,
            owner_pem,
            owner_key,
            "owner.sushanth",
            EVALUATION_TIME,
        )
        return True, decision, None
    except ReceiptError as exc:
        return False, None, str(exc)


def build_case(family: str, index: int) -> dict:
    trusted_private, trusted_pem, trusted_key = key_fixture("chain-governance-trusted")
    attacker_private, attacker_pem, attacker_key = key_fixture(
        f"chain-governance-attacker-{index}"
    )
    review = signed_review_fixture()
    authorization = authorization_fixture(review, "governance.release", trusted_key)
    pem = trusted_pem
    expected_key = trusted_key
    expected_id = "governance.release"
    signing_key: Ed25519PrivateKey | None = trusted_private

    if family == "direct-ungoverned-owner":
        accepted, decision, error = evaluate_direct_owner(review)
    else:
        if family == "blocker-deletion":
            review["publication_blockers"].pop(index % 2)
            authorization["signed_review_decision_sha256"] = hashlib.sha256(
                canonical(review)
            ).hexdigest()
        elif family == "coherent-governance-key-substitution":
            authorization["governance_key_id"] = attacker_key
            pem = attacker_pem
            signing_key = attacker_private
        elif family == "expected-key-substitution":
            expected_key = attacker_key
        elif family == "governance-identity-substitution":
            authorization["governance_id"] = f"governance.attacker.{index:02d}"
        elif family == "candidate-substitution":
            authorization["candidate_commit"] = hashlib.sha1(
                f"candidate-{index}".encode()
            ).hexdigest()
        elif family == "review-decision-digest-substitution":
            authorization["signed_review_decision_sha256"] = hashlib.sha256(
                f"review-{index}".encode()
            ).hexdigest()
        elif family == "reviewer-registry-substitution":
            authorization["reviewer_registry_sha256"] = hashlib.sha256(
                f"registry-{index}".encode()
            ).hexdigest()
        elif family == "reviewer-identity-key-substitution":
            field, value = (
                ("reviewer_id", f"reviewer.attacker.{index:02d}"),
                ("reviewer_key_id", hashlib.sha256(f"reviewer-{index}".encode()).hexdigest()),
            )[index % 2]
            authorization[field] = value
        elif family == "release-contract-substitution":
            field, value = (
                ("version", "0.2.1"),
                ("release_tag", "v0.2.1"),
                ("action", "approve-review"),
            )[index % 3]
            authorization[field] = value
        elif family == "invalid-time-window":
            if index % 2:
                authorization["authorized_at"] = "2026-12-11T09:30:01Z"
                authorization["expires_at"] = "2026-12-12T09:30:01Z"
            else:
                authorization["authorized_at"] = "2026-12-10T09:00:00Z"
                authorization["expires_at"] = "2026-12-11T09:30:00Z"
        elif family == "signature-body-mutation":
            sign(authorization, signing_key)
            authorization["expires_at"] = "2026-12-13T09:00:00Z"
            signing_key = None
        elif family == "review-verification-downgrade":
            field = (
                "receipt_structurally_accepted",
                "receipt_signature_verified",
                "reviewer_registry_bound",
                "review_decision",
            )[index % 4]
            review[field] = "changes_required" if field == "review_decision" else False
            authorization["signed_review_decision_sha256"] = hashlib.sha256(
                canonical(review)
            ).hexdigest()
        else:
            raise ValueError(family)
        if signing_key is not None:
            sign(authorization, signing_key)
        accepted, decision, error = evaluate_governance(
            review, authorization, pem, expected_key, expected_id
        )
    return {
        "family": family,
        "index": index,
        "signed_review_decision": review,
        "governance_authorization": authorization,
        "governance_public_key_pem": pem,
        "expected_governance_key_id": expected_key,
        "expected_governance_id": expected_id,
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
        "direct-ungoverned-owner",
        "blocker-deletion",
        "coherent-governance-key-substitution",
        "expected-key-substitution",
        "governance-identity-substitution",
        "candidate-substitution",
        "review-decision-digest-substitution",
        "reviewer-registry-substitution",
        "reviewer-identity-key-substitution",
        "release-contract-substitution",
        "invalid-time-window",
        "signature-body-mutation",
        "review-verification-downgrade",
    ]
    cases = [build_case(family, index) for family in families for index in range(32)]
    private, pem, key_id = key_fixture("chain-governance-trusted")
    review = signed_review_fixture()
    authorization = authorization_fixture(review, "governance.release", key_id)
    sign(authorization, private)
    controls = []
    for name, evaluation_time in (
        ("early-valid-window", "2026-12-11T09:00:00Z"),
        ("late-valid-window", "2026-12-12T08:59:59Z"),
    ):
        accepted, decision, error = evaluate_governance(
            review,
            authorization,
            pem,
            key_id,
            "governance.release",
            evaluation_time,
        )
        controls.append(
            {
                "name": name,
                "signed_review_decision": review,
                "governance_authorization": authorization,
                "governance_public_key_pem": pem,
                "expected_governance_key_id": key_id,
                "expected_governance_id": "governance.release",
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
        "schema": "agnxiv.v020-release-authorization-chain-stress/1",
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
