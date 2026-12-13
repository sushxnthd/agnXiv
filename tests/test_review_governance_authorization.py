from __future__ import annotations

import base64
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from typer.testing import CliRunner

from agnxiv.cli import app
from agnxiv.review import (
    ReceiptError,
    canonical,
    verify_owner_release_authorization,
    verify_review_governance_authorization,
    verify_signed_review_receipt,
)

runner = CliRunner()
EVALUATION_TIME = "2026-12-11T09:30:00Z"
ROOT = Path(__file__).resolve().parents[1]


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


def authorization_fixture(review: dict) -> tuple[dict, str, str]:
    private, pem, key_id = key_fixture("agnxiv-governance-test")
    authorization = {
        "schema": "agnxiv.review-governance-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "signed_review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "reviewer_id": review["reviewer_id"],
        "reviewer_key_id": review["reviewer_key_id"],
        "release_tag": "v0.2.0",
        "action": "accept-review-governance-risk",
        "governance_id": "governance.release",
        "governance_key_id": key_id,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
    }
    authorization["signature"] = base64.b64encode(
        private.sign(canonical(authorization))
    ).decode("ascii")
    return authorization, pem, key_id


def verify(review: dict, authorization: dict, pem: str, key_id: str) -> dict:
    return verify_review_governance_authorization(
        review,
        authorization,
        pem,
        key_id,
        "governance.release",
        EVALUATION_TIME,
    )


def test_governance_authorization_accepts_exact_fixture_contract() -> None:
    review = signed_review_fixture()
    authorization, pem, key_id = authorization_fixture(review)
    decision = verify(review, authorization, pem, key_id)
    assert decision["schema"].endswith("/3")
    assert decision["governance_authorization_verified"] is True
    assert decision["release_authorized"] is False
    assert decision["publication_blockers"] == [
        "explicit_owner_release_authorization_required"
    ]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("candidate_commit", "d" * 40, "candidate binding"),
        ("reviewer_registry_sha256", "d" * 64, "reviewer-registry binding"),
        ("reviewer_id", "reviewer.beta", "reviewer binding"),
        ("reviewer_key_id", "d" * 64, "reviewer-key binding"),
        ("release_tag", "v0.2.1", "release tag"),
        ("action", "approve-review", "governance action"),
    ],
)
def test_governance_authorization_rejects_bound_mutations(
    field: str, value: str, message: str
) -> None:
    review = signed_review_fixture()
    authorization, pem, key_id = authorization_fixture(review)
    authorization[field] = value
    with pytest.raises(ReceiptError, match=message):
        verify(review, authorization, pem, key_id)


def test_governance_authorization_rejects_deleted_blocker() -> None:
    review = signed_review_fixture()
    authorization, pem, key_id = authorization_fixture(review)
    review["publication_blockers"].pop(0)
    authorization["signed_review_decision_sha256"] = hashlib.sha256(
        canonical(review)
    ).hexdigest()
    with pytest.raises(ReceiptError, match="blocker closure"):
        verify(review, authorization, pem, key_id)


def test_cli_exports_atomic_governed_decision(tmp_path: Path) -> None:
    review = signed_review_fixture()
    authorization, pem, key_id = authorization_fixture(review)
    review_path = tmp_path / "review.json"
    authorization_path = tmp_path / "authorization.json"
    key_path = tmp_path / "governance.pem"
    output = tmp_path / "governed.json"
    review_path.write_text(json.dumps(review))
    authorization_path.write_text(json.dumps(authorization))
    key_path.write_text(pem)
    result = runner.invoke(
        app,
        [
            "verify-review-governance-authorization",
            str(review_path),
            str(authorization_path),
            str(key_path),
            "--expected-governance-key-id",
            key_id,
            "--expected-governance-id",
            "governance.release",
            "--evaluation-time-utc",
            EVALUATION_TIME,
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text())["governance_authorization_verified"] is True
    assert not (tmp_path / ".governed.json.tmp").exists()


def test_actual_signed_review_output_is_chainable_only_after_governance() -> None:
    reviewer_private, reviewer_pem, reviewer_key_id = key_fixture("chain-reviewer")
    handoff_body = {
        "schema": "agnxiv.independent-security-review-handoff/1",
        "version": "0.2.0",
        "candidate_commit": "a" * 40,
        "pull_request": 50,
        "review_bundle": {"sha256": "d" * 64},
        "scope": [{"path": "SECURITY.md"}],
        "required_attack_classes": ["trust-root-substitution"],
        "residual_risk_questions": ["Is the reviewer independent?"],
        "authorization": {"release_authorized": False},
    }
    handoff = dict(handoff_body)
    handoff["content_sha256"] = hashlib.sha256(canonical(handoff_body)).hexdigest()
    registry_body = {
        "schema": "agnxiv.independent-security-reviewer-registry/1",
        "handoff_content_sha256": handoff["content_sha256"],
        "review_scope": "v0.2.0-independent-security-review",
        "reviewers": [
            {
                "reviewer_id": "reviewer.alpha",
                "reviewer": "Review Fixture",
                "key_id": reviewer_key_id,
                "public_key_pem": reviewer_pem,
                "status": "active",
            }
        ],
    }
    registry = dict(registry_body)
    registry["content_sha256"] = hashlib.sha256(canonical(registry_body)).hexdigest()
    receipt = {
        "schema": "agnxiv.independent-security-review-receipt/2",
        "candidate_commit": handoff["candidate_commit"],
        "handoff_content_sha256": handoff["content_sha256"],
        "review_bundle_sha256": handoff["review_bundle"]["sha256"],
        "reviewer": "Review Fixture",
        "independent": True,
        "decision": "approved",
        "attack_classes": ["trust-root-substitution"],
        "reviewed_artifacts": ["SECURITY.md"],
        "findings": "Fixture-only bounded review.",
        "reviewer_id": "reviewer.alpha",
        "reviewer_key_id": reviewer_key_id,
    }
    receipt["signature"] = base64.b64encode(
        reviewer_private.sign(canonical(receipt))
    ).decode("ascii")
    signed_review = verify_signed_review_receipt(
        handoff, receipt, registry, registry["content_sha256"]
    )
    owner_private, owner_pem, owner_key_id = key_fixture("chain-owner")
    owner_authorization = {
        "schema": "agnxiv.owner-release-authorization/1",
        "version": "0.2.0",
        "candidate_commit": signed_review["candidate_commit"],
        "review_decision_sha256": hashlib.sha256(canonical(signed_review)).hexdigest(),
        "reviewer_registry_sha256": signed_review["reviewer_registry_sha256"],
        "release_tag": "v0.2.0",
        "action": "authorize-public-release",
        "owner_id": "owner.sushanth",
        "owner_key_id": owner_key_id,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
    }
    owner_authorization["signature"] = base64.b64encode(
        owner_private.sign(canonical(owner_authorization))
    ).decode("ascii")
    with pytest.raises(ReceiptError, match="field closure"):
        verify_owner_release_authorization(
            signed_review,
            owner_authorization,
            owner_pem,
            owner_key_id,
            "owner.sushanth",
            EVALUATION_TIME,
        )
    governance_authorization, governance_pem, governance_key_id = authorization_fixture(
        signed_review
    )
    governed = verify(
        signed_review,
        governance_authorization,
        governance_pem,
        governance_key_id,
    )
    owner_authorization["review_decision_sha256"] = hashlib.sha256(
        canonical(governed)
    ).hexdigest()
    owner_authorization["signature"] = base64.b64encode(
        owner_private.sign(canonical({
            key: value for key, value in owner_authorization.items() if key != "signature"
        }))
    ).decode("ascii")
    owner_decision = verify_owner_release_authorization(
        governed,
        owner_authorization,
        owner_pem,
        owner_key_id,
        "owner.sushanth",
        EVALUATION_TIME,
    )
    assert owner_decision["release_authorized"] is True


def test_frozen_release_authorization_chain_evidence_and_checker(tmp_path: Path) -> None:
    stress = ROOT / "results/v020_release_authorization_chain/stress.json.gz"
    corpus = json.loads(gzip.decompress(stress.read_bytes()))
    assert len(corpus["cases"]) == 416
    assert sum(row["accepted"] for row in corpus["cases"]) == 0
    assert len(corpus["controls"]) == 2
    assert all(row["accepted"] for row in corpus["controls"])
    output = tmp_path / "audit.json"
    subprocess.run(
        [
            sys.executable,
            "scripts/check_v020_release_authorization_chain.py",
            str(stress),
            "--output",
            str(output),
        ],
        cwd=ROOT,
        check=True,
    )
    audit = json.loads(output.read_text())
    assert audit["status"] == "passed"
    assert audit["checker_disagreements"] == 0
    assert audit["real_release_authorized"] is False


def test_release_authorization_chain_checker_has_no_production_import() -> None:
    source = (ROOT / "scripts/check_v020_release_authorization_chain.py").read_text()
    assert "from agnxiv" not in source
    assert "import agnxiv" not in source
