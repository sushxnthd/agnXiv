from __future__ import annotations

import base64
import gzip
import hashlib
import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from typer.testing import CliRunner

from agnxiv.cli import app
from agnxiv.review import ReceiptError, canonical, verify_signed_review_receipt

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = json.loads((ROOT / "results/v020_security_review_handoff/handoff.json").read_text())
STRESS = json.loads(
    gzip.decompress((ROOT / "results/v020_security_review_handoff/stress.json.gz").read_bytes())
)
runner = CliRunner()


def fixture() -> tuple[dict, dict, dict]:
    private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"agnxiv-test-reviewer").digest())
    public = private.public_key()
    public_pem = public.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("ascii")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    key_id = hashlib.sha256(raw).hexdigest()
    registry = {
        "schema": "agnxiv.independent-security-reviewer-registry/1",
        "handoff_content_sha256": HANDOFF["content_sha256"],
        "review_scope": "v0.2.0-independent-security-review",
        "reviewers": [{
            "reviewer_id": "reviewer.alpha",
            "reviewer": "Independent Reviewer Alpha",
            "key_id": key_id,
            "public_key_pem": public_pem,
            "status": "active",
        }],
    }
    registry["content_sha256"] = hashlib.sha256(canonical(registry)).hexdigest()
    receipt = dict(STRESS["controls"][0]["receipt"])
    receipt.update({
        "schema": "agnxiv.independent-security-review-receipt/2",
        "reviewer": "Independent Reviewer Alpha",
        "reviewer_id": "reviewer.alpha",
        "reviewer_key_id": key_id,
    })
    receipt["signature"] = base64.b64encode(private.sign(canonical(receipt))).decode("ascii")
    return HANDOFF, receipt, registry


def test_signed_receipt_accepts_without_authorizing_release() -> None:
    handoff, receipt, registry = fixture()
    decision = verify_signed_review_receipt(
        handoff, receipt, registry, registry["content_sha256"]
    )
    assert decision["receipt_signature_verified"] is True
    assert decision["reviewer_registry_bound"] is True
    assert decision["release_authorized"] is False


def test_signed_receipt_rejects_body_mutation() -> None:
    handoff, receipt, registry = fixture()
    receipt["findings"] += " altered"
    with pytest.raises(ReceiptError, match="signature verification"):
        verify_signed_review_receipt(
            handoff, receipt, registry, registry["content_sha256"]
        )


def test_signed_receipt_rejects_revoked_reviewer() -> None:
    handoff, receipt, registry = fixture()
    registry["reviewers"][0]["status"] = "revoked"
    body = dict(registry)
    body.pop("content_sha256")
    registry["content_sha256"] = hashlib.sha256(canonical(body)).hexdigest()
    with pytest.raises(ReceiptError, match="not active"):
        verify_signed_review_receipt(
            handoff, receipt, registry, registry["content_sha256"]
        )


def test_signed_receipt_rejects_coherent_registry_substitution() -> None:
    handoff, receipt, trusted_registry = fixture()
    attacker = Ed25519PrivateKey.from_private_bytes(
        hashlib.sha256(b"agnxiv-attacker-reviewer").digest()
    )
    public = attacker.public_key()
    public_pem = public.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("ascii")
    raw = public.public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    key_id = hashlib.sha256(raw).hexdigest()
    substituted = {
        "schema": "agnxiv.independent-security-reviewer-registry/1",
        "handoff_content_sha256": handoff["content_sha256"],
        "review_scope": "v0.2.0-independent-security-review",
        "reviewers": [{
            "reviewer_id": "reviewer.attacker",
            "reviewer": "Substituted Reviewer",
            "key_id": key_id,
            "public_key_pem": public_pem,
            "status": "active",
        }],
    }
    substituted["content_sha256"] = hashlib.sha256(canonical(substituted)).hexdigest()
    receipt.update({
        "reviewer_id": "reviewer.attacker",
        "reviewer": "Substituted Reviewer",
        "reviewer_key_id": key_id,
    })
    unsigned = dict(receipt)
    unsigned.pop("signature")
    receipt["signature"] = base64.b64encode(
        attacker.sign(canonical(unsigned))
    ).decode("ascii")
    with pytest.raises(ReceiptError, match="trust anchor mismatch"):
        verify_signed_review_receipt(
            handoff,
            receipt,
            substituted,
            trusted_registry["content_sha256"],
        )


@pytest.mark.parametrize("expected", ["", "A" * 64, "0" * 63, "g" * 64])
def test_signed_receipt_rejects_malformed_registry_anchor(expected: str) -> None:
    handoff, receipt, registry = fixture()
    with pytest.raises(ReceiptError, match="expected reviewer registry digest"):
        verify_signed_review_receipt(handoff, receipt, registry, expected)


def test_cli_exports_atomic_signed_decision(tmp_path: Path) -> None:
    handoff, receipt, registry = fixture()
    paths = []
    for name, value in (("handoff", handoff), ("receipt", receipt), ("registry", registry)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value))
        paths.append(path)
    output = tmp_path / "decision.json"
    result = runner.invoke(
        app,
        [
            "verify-signed-review-receipt",
            *(str(path) for path in paths),
            "--expected-registry-sha256",
            registry["content_sha256"],
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text())["release_authorized"] is False
    assert not (tmp_path / ".decision.json.tmp").exists()


def test_cli_rejects_bad_signature_without_partial_output(tmp_path: Path) -> None:
    handoff, receipt, registry = fixture()
    receipt["signature"] = base64.b64encode(b"x" * 64).decode("ascii")
    paths = []
    for name, value in (("handoff", handoff), ("receipt", receipt), ("registry", registry)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value))
        paths.append(path)
    output = tmp_path / "decision.json"
    result = runner.invoke(
        app,
        [
            "verify-signed-review-receipt",
            *(str(path) for path in paths),
            "--expected-registry-sha256",
            registry["content_sha256"],
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 2
    decision = json.loads(output.read_text())
    assert decision["receipt_signature_verified"] is False
    assert decision["release_authorized"] is False
    assert not (tmp_path / ".decision.json.tmp").exists()


def test_cli_missing_registry_anchor_exports_atomic_refusal(tmp_path: Path) -> None:
    handoff, receipt, registry = fixture()
    paths = []
    for name, value in (("handoff", handoff), ("receipt", receipt), ("registry", registry)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value))
        paths.append(path)
    output = tmp_path / "decision.json"
    result = runner.invoke(
        app,
        [
            "verify-signed-review-receipt",
            *(str(path) for path in paths),
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 2
    decision = json.loads(output.read_text())
    assert decision["receipt_signature_verified"] is False
    assert decision["reviewer_registry_sha256"] is None
    assert "expected reviewer registry digest" in decision["error"]
    assert decision["release_authorized"] is False
    assert not (tmp_path / ".decision.json.tmp").exists()
