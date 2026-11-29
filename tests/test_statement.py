import base64
import json
from pathlib import Path

import pytest

from agnxiv.environment import EnvironmentSpec
from agnxiv.models import Claim, Observation, VerificationPolicy
from agnxiv.pipeline import VerificationBundle
from agnxiv.provenance import (
    fingerprint_artifact,
    fingerprint_document,
    fingerprint_tree,
)
from agnxiv.registry import PublicationBinding
from agnxiv.statement import (
    PREDICATE_TYPE,
    STATEMENT_TYPE,
    AttestationSignatureError,
    build_verification_statement,
    generate_ed25519_keypair,
    sign_statement_ed25519,
    verify_statement_ed25519,
    verify_statement_with_keyring,
)
from agnxiv.verify import verify_numeric_claim


def _bundle(tmp_path: Path) -> VerificationBundle:
    repository = tmp_path / "repo"
    repository.mkdir()
    (repository / "analysis.py").write_text("print('accuracy: 90%')\n", encoding="utf-8")

    manuscript = tmp_path / "paper.txt"
    manuscript.write_text("Accuracy is 90%.\n", encoding="utf-8")

    artifact = tmp_path / "data.csv"
    artifact.write_text("x,y\n1,2\n", encoding="utf-8")

    claim = Claim(id="C1", text="Accuracy is 90%.", reported_value=0.9)
    policy = VerificationPolicy(kind="relative", tolerance=0.01)
    record = verify_numeric_claim(claim, [Observation(value=0.9)], policy)

    return VerificationBundle(
        claim=claim,
        manuscript=fingerprint_document(manuscript),
        provenance=fingerprint_tree(repository),
        artifacts=[fingerprint_artifact(artifact)],
        environment=EnvironmentSpec(),
        observation_method="explicit_json_path",
        observation_locator="metrics.accuracy",
        record=record,
    )


def test_statement_binds_manuscript_repository_and_artifact(tmp_path: Path) -> None:
    statement = build_verification_statement(_bundle(tmp_path))

    assert statement["_type"] == STATEMENT_TYPE
    assert statement["predicateType"] == PREDICATE_TYPE
    assert len(statement["subject"]) == 3
    assert statement["predicate"]["result"]["verdict"] == "VERIFIED"
    assert statement["predicate"]["verificationAuthority"] == {
        "kind": None,
        "evidenceSha256": None,
    }


def test_ed25519_dsse_round_trip(tmp_path: Path) -> None:
    statement = build_verification_statement(_bundle(tmp_path))
    private_key, public_key, key_id = generate_ed25519_keypair()

    envelope = sign_statement_ed25519(statement, private_key)
    verified = verify_statement_ed25519(envelope, public_key)

    assert verified == statement
    assert envelope.signatures[0].keyid == key_id


def test_tampered_dsse_payload_is_rejected(tmp_path: Path) -> None:
    statement = build_verification_statement(_bundle(tmp_path))
    private_key, public_key, _ = generate_ed25519_keypair()
    envelope = sign_statement_ed25519(statement, private_key)

    payload = json.loads(base64.b64decode(envelope.payload))
    payload["predicate"]["result"]["verdict"] = "CONTRADICTED"
    envelope.payload = base64.b64encode(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")

    with pytest.raises(AttestationSignatureError):
        verify_statement_ed25519(envelope, public_key)


def test_tampered_payload_type_is_rejected(tmp_path: Path) -> None:
    statement = build_verification_statement(_bundle(tmp_path))
    private_key, public_key, _ = generate_ed25519_keypair()
    envelope = sign_statement_ed25519(statement, private_key)
    envelope.payloadType = "application/json"

    with pytest.raises(AttestationSignatureError):
        verify_statement_ed25519(envelope, public_key)


def test_keyring_verifier_accepts_retired_key_and_rejects_revoked(
    tmp_path: Path,
) -> None:
    statement = build_verification_statement(_bundle(tmp_path))
    retired_private, retired_public, retired_id = generate_ed25519_keypair()
    envelope = sign_statement_ed25519(statement, retired_private)

    trusted_keyring = {
        "keys": [
            {
                "key_id": retired_id,
                "algorithm": "Ed25519",
                "public_key_pem": retired_public.decode("ascii"),
                "status": "retired",
                "trusted_for_historical_records": True,
                "signs_new_records": False,
            }
        ]
    }
    assert verify_statement_with_keyring(envelope, trusted_keyring) == statement

    revoked_keyring = {
        "keys": [
            {
                **trusted_keyring["keys"][0],
                "status": "revoked",
                "trusted_for_historical_records": False,
            }
        ]
    }
    with pytest.raises(AttestationSignatureError, match="revoked"):
        verify_statement_with_keyring(envelope, revoked_keyring)


def test_statement_binds_publication_registry_metadata(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    bundle.publication = PublicationBinding(
        registry="crossref",
        doi="10.1145/1234.5678",
        title="A reproducible result",
        publisher="Example Publisher",
        work_type="journal-article",
        published="2026-10-01",
        canonical_url="https://doi.org/10.1145/1234.5678",
        member="123",
        retrieved_at="2026-10-19T00:00:00Z",
        registry_record_sha256="a" * 64,
    )
    statement = build_verification_statement(bundle)
    publication = statement["predicate"]["publication"]
    assert publication["doi"] == "10.1145/1234.5678"
    assert publication["registry"] == "crossref"
    assert publication["registry_record_sha256"] == "a" * 64
