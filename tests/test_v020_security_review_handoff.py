from __future__ import annotations

import ast
import gzip
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "scripts/verify_v020_security_review_receipt.py"
INDEPENDENT = ROOT / "scripts/check_v020_security_review_handoff_stress.py"
HANDOFF = ROOT / "results/v020_security_review_handoff/handoff.json"
STRESS = ROOT / "results/v020_security_review_handoff/stress.json.gz"
AUDIT = ROOT / "results/v020_security_review_handoff/audit.json"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_controls_are_accepted_without_release_authorization() -> None:
    primary = load(PRIMARY, "review_receipt_primary_test")
    handoff = json.loads(HANDOFF.read_text())
    controls = json.loads(gzip.decompress(STRESS.read_bytes()))["controls"]
    for item in controls:
        decision = primary.verify(handoff, item["receipt"])
        assert decision["receipt_structurally_accepted"] is True
        assert decision["release_authorized"] is False


def test_authorization_injection_is_rejected() -> None:
    primary = load(PRIMARY, "review_receipt_primary_injection")
    handoff = json.loads(HANDOFF.read_text())
    receipt = json.loads(gzip.decompress(STRESS.read_bytes()))["controls"][0]["receipt"]
    receipt["release_authorized"] = True
    with pytest.raises(primary.ReceiptError):
        primary.verify(handoff, receipt)


def test_frozen_stress_audit_passes() -> None:
    audit = json.loads(AUDIT.read_text())
    assert audit["adversarial_cases"] == 1024
    assert audit["false_passes"] == 0
    assert audit["false_rejects"] == 0
    assert audit["independent_checker_disagreements"] == 0
    assert audit["release_authorized"] is False
    assert audit["status"] == "passed"


def test_checkers_have_no_optimizable_asserts() -> None:
    for path in (PRIMARY, INDEPENDENT):
        tree = ast.parse(path.read_text())
        assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))


def test_independent_checker_does_not_import_primary() -> None:
    source = INDEPENDENT.read_text()
    assert "verify_v020_security_review_receipt" not in source
    assert "importlib" not in source
