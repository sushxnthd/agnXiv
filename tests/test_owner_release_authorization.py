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
)

runner = CliRunner()
EVALUATION_TIME = "2026-12-11T09:30:00Z"
ROOT = Path(__file__).resolve().parents[1]


def fixture() -> tuple[dict, dict, str, str]:
    private = Ed25519PrivateKey.from_private_bytes(
        hashlib.sha256(b"agnxiv-owner-authorization-test").digest()
    )
    public = private.public_key()
    pem = public.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    raw = public.public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    key_id = hashlib.sha256(raw).hexdigest()
    review = {
        "schema": "agnxiv.independent-security-review-receipt-decision/3",
        "receipt_structurally_accepted": True,
        "receipt_signature_verified": True,
        "reviewer_registry_bound": True,
        "reviewer_registry_sha256": "b" * 64,
        "reviewer_id": "reviewer.alpha",
        "reviewer_key_id": "c" * 64,
        "review_decision": "approved",
        "candidate_commit": "a" * 40,
        "governance_authorization_verified": True,
        "governance_authorization_sha256": "d" * 64,
        "governance_id": "governance.release",
        "governance_key_id": "e" * 64,
        "release_authorized": False,
        "publication_blockers": ["explicit_owner_release_authorization_required"],
    }
    authorization = {
        "schema": "agnxiv.owner-release-authorization/1",
        "version": "0.2.0",
        "candidate_commit": review["candidate_commit"],
        "review_decision_sha256": hashlib.sha256(canonical(review)).hexdigest(),
        "reviewer_registry_sha256": review["reviewer_registry_sha256"],
        "release_tag": "v0.2.0",
        "action": "authorize-public-release",
        "owner_id": "owner.sushanth",
        "owner_key_id": key_id,
        "authorized_at": "2026-12-11T09:00:00Z",
        "expires_at": "2026-12-12T09:00:00Z",
    }
    authorization["signature"] = base64.b64encode(
        private.sign(canonical(authorization))
    ).decode("ascii")
    return review, authorization, pem, key_id


def verify(review: dict, authorization: dict, pem: str, key_id: str) -> dict:
    return verify_owner_release_authorization(
        review,
        authorization,
        pem,
        key_id,
        "owner.sushanth",
        EVALUATION_TIME,
    )


def test_owner_authorization_accepts_exact_fixture_contract() -> None:
    review, authorization, pem, key_id = fixture()
    decision = verify(review, authorization, pem, key_id)
    assert decision["release_authorized"] is True
    assert decision["candidate_commit"] == review["candidate_commit"]
    assert decision["publication_blockers"] == []


@pytest.mark.parametrize(
    ("target", "field", "value", "message"),
    [
        ("authorization", "candidate_commit", "d" * 40, "candidate binding"),
        ("authorization", "reviewer_registry_sha256", "d" * 64, "reviewer-registry binding"),
        ("authorization", "release_tag", "v0.2.1", "release tag"),
        ("review", "review_decision", "changes_required", "review approval"),
        ("review", "receipt_signature_verified", False, "review receipt signature"),
    ],
)
def test_owner_authorization_rejects_bound_mutations(
    target: str, field: str, value: object, message: str
) -> None:
    review, authorization, pem, key_id = fixture()
    selected = review if target == "review" else authorization
    selected[field] = value
    with pytest.raises(ReceiptError, match=message):
        verify(review, authorization, pem, key_id)


def test_owner_authorization_rejects_unresolved_independence_blocker() -> None:
    review, authorization, pem, key_id = fixture()
    review["publication_blockers"].insert(
        0, "reviewer_real_world_independence_not_established"
    )
    with pytest.raises(ReceiptError, match="unresolved publication blockers"):
        verify(review, authorization, pem, key_id)


def test_owner_authorization_rejects_direct_signed_review_output() -> None:
    review, authorization, pem, key_id = fixture()
    for field in (
        "governance_authorization_verified",
        "governance_authorization_sha256",
        "governance_id",
        "governance_key_id",
    ):
        review.pop(field)
    review["schema"] = "agnxiv.independent-security-review-receipt-decision/2"
    review["publication_blockers"] = [
        "reviewer_registry_commitment_governance_not_established",
        "reviewer_real_world_independence_not_established",
        "explicit_owner_release_authorization_required",
    ]
    authorization["review_decision_sha256"] = hashlib.sha256(canonical(review)).hexdigest()
    with pytest.raises(ReceiptError, match="review decision field closure"):
        verify(review, authorization, pem, key_id)


@pytest.mark.parametrize(
    ("authorized_at", "expires_at", "message"),
    [
        ("2026-12-10T09:00:00Z", "2026-12-11T09:30:00Z", "expired"),
        ("2026-12-11T09:30:01Z", "2026-12-12T09:30:01Z", "future"),
    ],
)
def test_owner_authorization_rejects_invalid_time_window(
    authorized_at: str, expires_at: str, message: str
) -> None:
    review, authorization, pem, key_id = fixture()
    authorization["authorized_at"] = authorized_at
    authorization["expires_at"] = expires_at
    with pytest.raises(ReceiptError, match=message):
        verify(review, authorization, pem, key_id)


def write_cli_fixture(tmp_path: Path) -> tuple[list[str], Path]:
    review, authorization, pem, key_id = fixture()
    review_path = tmp_path / "review.json"
    authorization_path = tmp_path / "authorization.json"
    key_path = tmp_path / "owner.pem"
    review_path.write_text(json.dumps(review))
    authorization_path.write_text(json.dumps(authorization))
    key_path.write_text(pem)
    output = tmp_path / "decision.json"
    args = [
        "verify-owner-release-authorization",
        str(review_path),
        str(authorization_path),
        str(key_path),
        "--expected-owner-key-id",
        key_id,
        "--expected-owner-id",
        "owner.sushanth",
        "--evaluation-time-utc",
        EVALUATION_TIME,
        "--output",
        str(output),
    ]
    return args, output


def test_cli_exports_atomic_owner_decision(tmp_path: Path) -> None:
    args, output = write_cli_fixture(tmp_path)
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text())["release_authorized"] is True
    assert not (tmp_path / ".decision.json.tmp").exists()


def test_cli_bad_signature_exports_atomic_refusal(tmp_path: Path) -> None:
    args, output = write_cli_fixture(tmp_path)
    authorization_path = Path(args[2])
    authorization = json.loads(authorization_path.read_text())
    authorization["signature"] = base64.b64encode(b"x" * 64).decode("ascii")
    authorization_path.write_text(json.dumps(authorization))
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    decision = json.loads(output.read_text())
    assert decision["release_authorized"] is False
    assert "signature verification" in decision["error"]
    assert not (tmp_path / ".decision.json.tmp").exists()


def test_cli_refuses_to_overwrite_existing_decision(tmp_path: Path) -> None:
    args, output = write_cli_fixture(tmp_path)
    sentinel = {"sentinel": True}
    output.write_text(json.dumps(sentinel))
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert json.loads(output.read_text()) == sentinel


def test_frozen_owner_authorization_evidence_and_independent_checker(
    tmp_path: Path,
) -> None:
    stress = ROOT / "results/v020_owner_release_authorization/stress.json.gz"
    corpus = json.loads(gzip.decompress(stress.read_bytes()))
    assert len(corpus["cases"]) == 384
    assert sum(row["accepted"] for row in corpus["cases"]) == 0
    assert len(corpus["controls"]) == 2
    assert all(row["accepted"] for row in corpus["controls"])
    output = tmp_path / "audit.json"
    subprocess.run(
        [
            sys.executable,
            "scripts/check_v020_owner_release_authorization.py",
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


def test_independent_checker_has_no_production_import() -> None:
    source = (
        ROOT / "scripts/check_v020_owner_release_authorization.py"
    ).read_text()
    assert "from agnxiv" not in source
    assert "import agnxiv" not in source
