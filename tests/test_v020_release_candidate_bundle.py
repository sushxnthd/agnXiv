import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_verifier():
    spec = importlib.util.spec_from_file_location(
        "candidate_bundle_verifier",
        ROOT / "scripts/verify_v020_release_candidate_bundle.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_candidate_bundle_verifier_fails_closed_on_bad_download():
    verifier = load_verifier()
    report = verifier.verify_bundle_bytes(b"not a zip", "0" * 64, "1" * 40)
    assert report["accepted"] is False
    assert "downloaded archive SHA-256 mismatch" in report["reasons"]
    assert any("invalid ZIP" in reason for reason in report["reasons"])


def test_current_candidate_independent_evidence_is_zero_false_pass():
    result = json.loads(
        (ROOT / "research/results/v020-release-candidate-bundle-review.json").read_text()
    )
    audit = json.loads(
        (
            ROOT
            / "research/results/v020-release-candidate-bundle-independent-audit.json"
        ).read_text()
    )
    stress = json.loads(
        (ROOT / "research/results/v020-release-candidate-bundle-stress.json").read_text()
    )
    assert result["accepted"] is True
    assert result["false_pass"] is False
    assert result["final_verdict"] == "UNABLE_TO_VERIFY"
    assert result["wheel_python_modules"] == result["sdist_python_modules"] == 39
    assert audit["passed"] is True
    assert audit["failures"] == []
    assert stress["attack_cases"] == 192
    assert stress["attack_false_passes"] == 0
    assert stress["accepted_controls"] == stress["valid_controls"] == 32


def test_independent_audit_does_not_import_primary_verifier():
    source = (ROOT / "scripts/audit_v020_release_candidate_bundle.py").read_text()
    assert "verify_v020_release_candidate_bundle" not in source
