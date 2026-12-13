"""Fail-closed structural verification for independent security-review receipts."""
from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import UTC, datetime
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
SIGNED_RECEIPT_KEYS = RECEIPT_KEYS | {
    "reviewer_id", "reviewer_key_id", "signature",
}
REGISTRY_KEYS = {
    "schema", "handoff_content_sha256", "review_scope", "reviewers",
    "content_sha256",
}
REVIEWER_KEYS = {
    "reviewer_id", "reviewer", "key_id", "public_key_pem", "status",
}
REVIEW_SCOPE = "v0.2.0-independent-security-review"
REVIEWER_ID = re.compile(r"[a-z0-9][a-z0-9._-]{2,63}\Z")
OWNER_ID = re.compile(r"[a-z0-9][a-z0-9._-]{2,63}\Z")
SIGNED_REVIEW_DECISION_KEYS = {
    "schema", "receipt_structurally_accepted", "receipt_signature_verified",
    "reviewer_registry_bound", "reviewer_registry_sha256", "reviewer_id",
    "reviewer_key_id", "review_decision", "candidate_commit",
    "release_authorized", "publication_blockers",
}
GOVERNED_REVIEW_DECISION_KEYS = SIGNED_REVIEW_DECISION_KEYS | {
    "governance_authorization_verified", "governance_authorization_sha256",
    "governance_id", "governance_key_id",
}
GOVERNANCE_AUTHORIZATION_KEYS = {
    "schema", "version", "candidate_commit", "signed_review_decision_sha256",
    "reviewer_registry_sha256", "reviewer_id", "reviewer_key_id", "release_tag",
    "action", "governance_id", "governance_key_id", "authorized_at",
    "expires_at", "signature",
}
OWNER_AUTHORIZATION_KEYS = {
    "schema", "version", "candidate_commit", "review_decision_sha256",
    "reviewer_registry_sha256", "release_tag", "action", "owner_id",
    "owner_key_id", "authorized_at", "expires_at", "signature",
}
OWNER_AUTHORIZATION_REQUIRED_BLOCKERS = [
    "explicit_owner_release_authorization_required",
]
GOVERNANCE_AUTHORIZATION_REQUIRED_BLOCKERS = [
    "reviewer_registry_commitment_governance_not_established",
    "reviewer_real_world_independence_not_established",
    "explicit_owner_release_authorization_required",
]


class ReceiptError(ValueError):
    """The handoff or receipt violates the closed review contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ReceiptError(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def prepare_review_receipt(
    handoff: dict[str, Any],
    *,
    reviewer: str,
    decision: str,
    reviewed_artifacts: list[str],
    findings: str,
    confirm_independent: bool,
    confirm_all_required_attack_classes: bool,
) -> dict[str, Any]:
    """Build a handoff-bound unsigned receipt without granting authority."""
    require(confirm_independent is True, "explicit independence confirmation required")
    require(
        confirm_all_required_attack_classes is True,
        "explicit required-attack-class confirmation required",
    )
    require(isinstance(reviewer, str) and reviewer.strip() == reviewer and bool(reviewer), "reviewer")
    require(isinstance(findings, str) and findings.strip(), "findings")
    require(
        isinstance(reviewed_artifacts, list)
        and bool(reviewed_artifacts)
        and all(isinstance(item, str) for item in reviewed_artifacts),
        "reviewed artifacts",
    )
    bundle = handoff.get("review_bundle")
    require(isinstance(bundle, dict), "review bundle")
    receipt: dict[str, Any] = {
        "schema": "agnxiv.independent-security-review-receipt/1",
        "candidate_commit": handoff.get("candidate_commit"),
        "handoff_content_sha256": handoff.get("content_sha256"),
        "review_bundle_sha256": bundle.get("sha256"),
        "reviewer": reviewer,
        "independent": True,
        "decision": decision,
        "attack_classes": handoff.get("required_attack_classes"),
        "reviewed_artifacts": reviewed_artifacts,
        "findings": findings,
    }
    # Reuse the verifier as the single closed-schema authority before export.
    verify_review_receipt(handoff, receipt)
    return receipt


def verify_review_receipt(
    handoff: dict[str, Any], receipt: dict[str, Any]
) -> dict[str, Any]:
    """Validate exact handoff/receipt bindings without authorizing publication."""
    require(set(handoff) == HANDOFF_KEYS, "handoff field closure")
    require(
        handoff.get("schema") == "agnxiv.independent-security-review-handoff/1",
        "handoff schema",
    )
    require(
        handoff.get("version") == "0.2.0" and handoff.get("pull_request") == 50,
        "handoff identity",
    )
    body = dict(handoff)
    claimed = body.pop("content_sha256")
    actual = hashlib.sha256(canonical(body)).hexdigest()
    require(
        claimed == actual and isinstance(claimed, str) and HEX64.fullmatch(claimed) is not None,
        "handoff digest",
    )
    auth = handoff.get("authorization")
    require(
        isinstance(auth, dict) and auth.get("release_authorized") is False,
        "handoff authorization",
    )

    require(set(receipt) == RECEIPT_KEYS, "receipt field closure")
    require(
        receipt.get("schema") == "agnxiv.independent-security-review-receipt/1",
        "receipt schema",
    )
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
    require(
        len(supplied) == len(set(supplied)) and set(supplied) == set(required),
        "attack-class closure",
    )
    artifacts = receipt.get("reviewed_artifacts")
    allowed = {item.get("path") for item in handoff.get("scope", []) if isinstance(item, dict)}
    require(isinstance(artifacts, list) and bool(artifacts), "reviewed artifacts")
    require(
        len(artifacts) == len(set(artifacts)) and set(artifacts) <= allowed,
        "reviewed-artifact closure",
    )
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


def _load_registry_key(public_key_pem: str) -> tuple[Any, str]:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:  # pragma: no cover - exercised in clean-wheel subprocess
        raise ReceiptError(
            "signed receipt verification requires `python -m pip install 'agnxiv[sign]'`"
        ) from exc
    try:
        key = serialization.load_pem_public_key(public_key_pem.encode("ascii"))
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ReceiptError("reviewer public key PEM") from exc
    require(isinstance(key, Ed25519PublicKey), "reviewer public key is not Ed25519")
    raw = key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return key, hashlib.sha256(raw).hexdigest()


def _verify_registry(
    handoff: dict[str, Any],
    registry: dict[str, Any],
    expected_registry_sha256: str,
) -> tuple[dict[str, tuple[dict[str, Any], Any]], str]:
    require(
        isinstance(expected_registry_sha256, str)
        and HEX64.fullmatch(expected_registry_sha256) is not None,
        "expected reviewer registry digest",
    )
    require(set(registry) == REGISTRY_KEYS, "reviewer registry field closure")
    require(
        registry.get("schema") == "agnxiv.independent-security-reviewer-registry/1",
        "reviewer registry schema",
    )
    body = dict(registry)
    claimed = body.pop("content_sha256")
    require(
        isinstance(claimed, str)
        and HEX64.fullmatch(claimed) is not None
        and hashlib.sha256(canonical(body)).hexdigest() == claimed,
        "reviewer registry digest",
    )
    require(
        claimed == expected_registry_sha256,
        "reviewer registry trust anchor mismatch",
    )
    require(
        registry.get("handoff_content_sha256") == handoff.get("content_sha256"),
        "reviewer registry handoff binding",
    )
    require(registry.get("review_scope") == REVIEW_SCOPE, "reviewer registry scope")
    reviewers = registry.get("reviewers")
    require(isinstance(reviewers, list) and bool(reviewers), "reviewer registry entries")
    by_id: dict[str, tuple[dict[str, Any], Any]] = {}
    key_ids: set[str] = set()
    for reviewer in reviewers:
        require(isinstance(reviewer, dict) and set(reviewer) == REVIEWER_KEYS, "reviewer entry")
        reviewer_id = reviewer.get("reviewer_id")
        name = reviewer.get("reviewer")
        key_id = reviewer.get("key_id")
        public_key_pem = reviewer.get("public_key_pem")
        require(
            isinstance(reviewer_id, str) and REVIEWER_ID.fullmatch(reviewer_id) is not None,
            "reviewer id",
        )
        require(isinstance(name, str) and name.strip() == name and bool(name), "reviewer name")
        require(
            isinstance(key_id, str) and HEX64.fullmatch(key_id) is not None,
            "reviewer key id",
        )
        require(isinstance(public_key_pem, str), "reviewer public key")
        require(reviewer.get("status") in {"active", "revoked"}, "reviewer status")
        key, computed_key_id = _load_registry_key(public_key_pem)
        require(computed_key_id == key_id, "reviewer public-key identifier")
        require(reviewer_id not in by_id, "duplicate reviewer id")
        require(key_id not in key_ids, "duplicate reviewer key id")
        by_id[reviewer_id] = (reviewer, key)
        key_ids.add(key_id)
    return by_id, claimed


def verify_signed_review_receipt(
    handoff: dict[str, Any],
    receipt: dict[str, Any],
    registry: dict[str, Any],
    expected_registry_sha256: str | None,
) -> dict[str, Any]:
    """Authenticate a receipt against an independently expected registry digest."""
    require(set(receipt) == SIGNED_RECEIPT_KEYS, "signed receipt field closure")
    require(
        receipt.get("schema") == "agnxiv.independent-security-review-receipt/2",
        "signed receipt schema",
    )
    structural = {key: receipt[key] for key in RECEIPT_KEYS}
    structural["schema"] = "agnxiv.independent-security-review-receipt/1"
    verify_review_receipt(handoff, structural)
    reviewers, registry_sha256 = _verify_registry(
        handoff, registry, expected_registry_sha256
    )
    reviewer_id = receipt.get("reviewer_id")
    require(isinstance(reviewer_id, str) and reviewer_id in reviewers, "registered reviewer")
    reviewer, public_key = reviewers[reviewer_id]
    require(reviewer["status"] == "active", "reviewer key is not active")
    require(receipt.get("reviewer") == reviewer["reviewer"], "reviewer name binding")
    require(receipt.get("reviewer_key_id") == reviewer["key_id"], "reviewer key binding")
    encoded_signature = receipt.get("signature")
    require(isinstance(encoded_signature, str), "receipt signature")
    try:
        signature = base64.b64decode(encoded_signature, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ReceiptError("receipt signature encoding") from exc
    require(len(signature) == 64, "receipt signature length")
    body = dict(receipt)
    body.pop("signature")
    try:
        public_key.verify(signature, canonical(body))
    except Exception as exc:  # cryptography raises InvalidSignature without stable text
        raise ReceiptError("receipt signature verification") from exc
    return {
        "schema": "agnxiv.independent-security-review-receipt-decision/2",
        "receipt_structurally_accepted": True,
        "receipt_signature_verified": True,
        "reviewer_registry_bound": True,
        "reviewer_registry_sha256": registry_sha256,
        "reviewer_id": reviewer_id,
        "reviewer_key_id": reviewer["key_id"],
        "review_decision": receipt["decision"],
        "candidate_commit": handoff["candidate_commit"],
        "release_authorized": False,
        "publication_blockers": [
            "reviewer_registry_commitment_governance_not_established",
            "reviewer_real_world_independence_not_established",
            "explicit_owner_release_authorization_required",
        ],
    }


def _parse_utc_timestamp(value: object, field: str) -> datetime:
    require(isinstance(value, str) and value.endswith("Z"), f"{field} timestamp")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ReceiptError(f"{field} timestamp") from exc
    require(
        parsed.tzinfo is not None
        and parsed.utcoffset() == UTC.utcoffset(parsed),
        f"{field} timestamp",
    )
    return parsed


def verify_review_governance_authorization(
    signed_review_decision: dict[str, Any],
    authorization: dict[str, Any],
    governance_public_key_pem: str,
    expected_governance_key_id: str | None,
    expected_governance_id: str | None,
    evaluation_time_utc: str | None = None,
) -> dict[str, Any]:
    """Authenticate bounded governance acceptance of residual review-process risk."""
    require(
        set(signed_review_decision) == SIGNED_REVIEW_DECISION_KEYS,
        "signed review decision field closure",
    )
    require(
        signed_review_decision.get("schema")
        == "agnxiv.independent-security-review-receipt-decision/2",
        "signed review decision schema",
    )
    require(
        signed_review_decision.get("receipt_structurally_accepted") is True,
        "review receipt acceptance",
    )
    require(
        signed_review_decision.get("receipt_signature_verified") is True,
        "review receipt signature",
    )
    require(
        signed_review_decision.get("reviewer_registry_bound") is True,
        "reviewer registry binding",
    )
    require(signed_review_decision.get("review_decision") == "approved", "review approval")
    require(
        signed_review_decision.get("release_authorized") is False,
        "signed review authorization boundary",
    )
    require(
        signed_review_decision.get("publication_blockers")
        == GOVERNANCE_AUTHORIZATION_REQUIRED_BLOCKERS,
        "signed review blocker closure",
    )
    candidate_commit = signed_review_decision.get("candidate_commit")
    registry_digest = signed_review_decision.get("reviewer_registry_sha256")
    reviewer_id = signed_review_decision.get("reviewer_id")
    reviewer_key_id = signed_review_decision.get("reviewer_key_id")
    require(
        isinstance(candidate_commit, str)
        and re.fullmatch(r"[0-9a-f]{40}", candidate_commit) is not None,
        "review candidate commit",
    )
    require(
        isinstance(registry_digest, str) and HEX64.fullmatch(registry_digest) is not None,
        "reviewer registry digest",
    )
    require(
        isinstance(reviewer_id, str) and REVIEWER_ID.fullmatch(reviewer_id) is not None,
        "reviewer id",
    )
    require(
        isinstance(reviewer_key_id, str) and HEX64.fullmatch(reviewer_key_id) is not None,
        "reviewer key id",
    )
    require(set(authorization) == GOVERNANCE_AUTHORIZATION_KEYS, "governance field closure")
    require(
        authorization.get("schema") == "agnxiv.review-governance-authorization/1",
        "governance authorization schema",
    )
    require(authorization.get("version") == "0.2.0", "release version")
    require(authorization.get("release_tag") == "v0.2.0", "release tag")
    require(
        authorization.get("action") == "accept-review-governance-risk",
        "governance action",
    )
    require(
        authorization.get("candidate_commit") == candidate_commit,
        "governance candidate binding",
    )
    require(
        authorization.get("reviewer_registry_sha256") == registry_digest,
        "governance reviewer-registry binding",
    )
    require(authorization.get("reviewer_id") == reviewer_id, "governance reviewer binding")
    require(
        authorization.get("reviewer_key_id") == reviewer_key_id,
        "governance reviewer-key binding",
    )
    signed_review_sha256 = hashlib.sha256(canonical(signed_review_decision)).hexdigest()
    require(
        authorization.get("signed_review_decision_sha256") == signed_review_sha256,
        "governance review-decision binding",
    )
    require(
        isinstance(expected_governance_key_id, str)
        and HEX64.fullmatch(expected_governance_key_id) is not None,
        "expected governance key id",
    )
    require(
        isinstance(expected_governance_id, str)
        and OWNER_ID.fullmatch(expected_governance_id) is not None,
        "expected governance id",
    )
    require(
        authorization.get("governance_id") == expected_governance_id,
        "governance identity binding",
    )
    public_key, computed_key_id = _load_registry_key(governance_public_key_pem)
    require(computed_key_id == expected_governance_key_id, "governance trust anchor mismatch")
    require(
        authorization.get("governance_key_id") == computed_key_id,
        "governance key binding",
    )
    authorized_at = _parse_utc_timestamp(
        authorization.get("authorized_at"), "governance authorized_at"
    )
    expires_at = _parse_utc_timestamp(
        authorization.get("expires_at"), "governance expires_at"
    )
    now = (
        _parse_utc_timestamp(evaluation_time_utc, "evaluation_time")
        if evaluation_time_utc is not None
        else datetime.now(UTC)
    )
    require(authorized_at < expires_at, "governance authorization time ordering")
    require(authorized_at <= now, "governance authorization from the future")
    require(now < expires_at, "governance authorization expired")
    signature_text = authorization.get("signature")
    require(isinstance(signature_text, str), "governance signature")
    try:
        signature = base64.b64decode(signature_text, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ReceiptError("governance signature encoding") from exc
    require(len(signature) == 64, "governance signature length")
    signed = dict(authorization)
    signed.pop("signature")
    try:
        public_key.verify(signature, canonical(signed))
    except Exception as exc:
        raise ReceiptError("governance signature verification") from exc
    governance_sha256 = hashlib.sha256(canonical(authorization)).hexdigest()
    return {
        **signed_review_decision,
        "schema": "agnxiv.independent-security-review-receipt-decision/3",
        "governance_authorization_verified": True,
        "governance_authorization_sha256": governance_sha256,
        "governance_id": expected_governance_id,
        "governance_key_id": computed_key_id,
        "publication_blockers": OWNER_AUTHORIZATION_REQUIRED_BLOCKERS,
    }


def verify_owner_release_authorization(
    review_decision: dict[str, Any],
    authorization: dict[str, Any],
    owner_public_key_pem: str,
    expected_owner_key_id: str | None,
    expected_owner_id: str | None,
    evaluation_time_utc: str | None = None,
) -> dict[str, Any]:
    """Verify a separately anchored owner signature over an approved review."""
    require(
        set(review_decision) == GOVERNED_REVIEW_DECISION_KEYS,
        "review decision field closure",
    )
    require(
        review_decision.get("schema")
        == "agnxiv.independent-security-review-receipt-decision/3",
        "review decision schema",
    )
    require(
        review_decision.get("receipt_structurally_accepted") is True,
        "review receipt acceptance",
    )
    require(
        review_decision.get("receipt_signature_verified") is True,
        "review receipt signature",
    )
    require(
        review_decision.get("reviewer_registry_bound") is True,
        "reviewer registry binding",
    )
    require(
        review_decision.get("governance_authorization_verified") is True,
        "governance authorization",
    )
    require(review_decision.get("review_decision") == "approved", "review approval")
    require(
        review_decision.get("release_authorized") is False,
        "review decision authorization boundary",
    )
    require(
        review_decision.get("publication_blockers")
        == OWNER_AUTHORIZATION_REQUIRED_BLOCKERS,
        "unresolved publication blockers",
    )
    reviewer_id = review_decision.get("reviewer_id")
    reviewer_key_id = review_decision.get("reviewer_key_id")
    governance_id = review_decision.get("governance_id")
    governance_key_id = review_decision.get("governance_key_id")
    governance_authorization_sha256 = review_decision.get(
        "governance_authorization_sha256"
    )
    require(
        isinstance(reviewer_id, str) and REVIEWER_ID.fullmatch(reviewer_id) is not None,
        "reviewer id",
    )
    require(
        isinstance(reviewer_key_id, str) and HEX64.fullmatch(reviewer_key_id) is not None,
        "reviewer key id",
    )
    require(
        isinstance(governance_id, str) and OWNER_ID.fullmatch(governance_id) is not None,
        "governance id",
    )
    require(
        isinstance(governance_key_id, str)
        and HEX64.fullmatch(governance_key_id) is not None,
        "governance key id",
    )
    require(
        isinstance(governance_authorization_sha256, str)
        and HEX64.fullmatch(governance_authorization_sha256) is not None,
        "governance authorization digest",
    )
    candidate_commit = review_decision.get("candidate_commit")
    registry_digest = review_decision.get("reviewer_registry_sha256")
    require(
        isinstance(candidate_commit, str)
        and re.fullmatch(r"[0-9a-f]{40}", candidate_commit) is not None,
        "review candidate commit",
    )
    require(
        isinstance(registry_digest, str) and HEX64.fullmatch(registry_digest) is not None,
        "reviewer registry digest",
    )
    require(
        set(authorization) == OWNER_AUTHORIZATION_KEYS,
        "owner authorization field closure",
    )
    require(
        authorization.get("schema") == "agnxiv.owner-release-authorization/1",
        "owner authorization schema",
    )
    require(authorization.get("version") == "0.2.0", "release version")
    require(authorization.get("release_tag") == "v0.2.0", "release tag")
    require(
        authorization.get("action") == "authorize-public-release",
        "release action",
    )
    require(
        authorization.get("candidate_commit") == candidate_commit,
        "owner candidate binding",
    )
    require(
        authorization.get("reviewer_registry_sha256") == registry_digest,
        "owner reviewer-registry binding",
    )
    review_sha256 = hashlib.sha256(canonical(review_decision)).hexdigest()
    require(
        authorization.get("review_decision_sha256") == review_sha256,
        "owner review-decision binding",
    )
    require(
        isinstance(expected_owner_key_id, str)
        and HEX64.fullmatch(expected_owner_key_id) is not None,
        "expected owner key id",
    )
    require(
        isinstance(expected_owner_id, str)
        and OWNER_ID.fullmatch(expected_owner_id) is not None,
        "expected owner id",
    )
    require(authorization.get("owner_id") == expected_owner_id, "owner identity binding")
    public_key, computed_key_id = _load_registry_key(owner_public_key_pem)
    require(computed_key_id == expected_owner_key_id, "owner trust anchor mismatch")
    require(authorization.get("owner_key_id") == computed_key_id, "owner key binding")
    authorized_at = _parse_utc_timestamp(authorization.get("authorized_at"), "authorized_at")
    expires_at = _parse_utc_timestamp(authorization.get("expires_at"), "expires_at")
    now = (
        _parse_utc_timestamp(evaluation_time_utc, "evaluation_time")
        if evaluation_time_utc is not None
        else datetime.now(UTC)
    )
    require(authorized_at < expires_at, "authorization time ordering")
    require(authorized_at <= now, "authorization from the future")
    require(now < expires_at, "authorization expired")
    signature_text = authorization.get("signature")
    require(isinstance(signature_text, str), "owner signature")
    try:
        signature = base64.b64decode(signature_text, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ReceiptError("owner signature encoding") from exc
    require(len(signature) == 64, "owner signature length")
    signed = dict(authorization)
    signed.pop("signature")
    try:
        public_key.verify(signature, canonical(signed))
    except Exception as exc:
        raise ReceiptError("owner signature verification") from exc
    return {
        "schema": "agnxiv.owner-release-decision/1",
        "review_decision_sha256": review_sha256,
        "candidate_commit": candidate_commit,
        "reviewer_registry_sha256": registry_digest,
        "reviewer_id": reviewer_id,
        "reviewer_key_id": reviewer_key_id,
        "governance_authorization_sha256": governance_authorization_sha256,
        "governance_id": governance_id,
        "governance_key_id": governance_key_id,
        "release_tag": "v0.2.0",
        "owner_id": expected_owner_id,
        "owner_key_id": computed_key_id,
        "authorized_at": authorization["authorized_at"],
        "expires_at": authorization["expires_at"],
        "release_authorized": True,
        "publication_blockers": [],
    }
