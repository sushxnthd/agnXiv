from __future__ import annotations

import ast
import copy
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent if (ROOT.parent / "scripts").is_dir() else ROOT


def load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


primary = load("release_freeze_primary", "scripts/verify_v020_release_freeze.py" if REPO_ROOT != ROOT else "verify_v020_release_freeze.py")
independent = load("release_freeze_independent", "scripts/audit_v020_release_freeze.py" if REPO_ROOT != ROOT else "audit_v020_release_freeze.py")


def fixture() -> dict:
    path = REPO_ROOT / "results/v020_release_freeze/input.json"
    if not path.exists():
        path = ROOT / "v020-release-freeze.json"
    return json.loads(path.read_text())


def test_real_candidate_is_valid_but_blocked() -> None:
    decision = primary.verify(fixture())
    assert decision["structurally_valid"] is True
    assert decision["machine_release_ready"] is False
    assert decision["release_authorized"] is False
    assert decision["blockers"] == [
        "current_head_independent_byte_audit_unavailable",
        "independent_human_review_pending",
    ]


def test_runtime_change_is_rejected() -> None:
    value = fixture()
    value["compare"]["changed_files"].append("src/agnxiv/cli.py")
    try:
        primary.verify(value)
    except primary.FreezeError:
        return
    raise AssertionError("runtime change was accepted")


def test_unproved_byte_pass_is_rejected() -> None:
    value = fixture()
    value["current_byte_audit"] = {"status": "passed"}
    try:
        primary.verify(value)
    except primary.FreezeError:
        return
    raise AssertionError("unproved byte audit was accepted")


def test_independent_checker_has_no_optimizable_asserts() -> None:
    path = REPO_ROOT / "scripts/audit_v020_release_freeze.py"
    if not path.exists():
        path = ROOT / "audit_v020_release_freeze.py"
    tree = ast.parse(path.read_text())
    assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))


def test_complete_machine_evidence_still_does_not_authorize_release() -> None:
    value = copy.deepcopy(fixture())
    value.pop("expected_decision")
    value["current_byte_audit"] = {
        "status": "passed",
        "candidate_commit": primary.CANDIDATE,
        "candidate_zip_sha256": "a" * 64,
        "review_zip_sha256": "b" * 64,
        "result_sha256": "c" * 64,
        "false_passes": 0,
    }
    value["human_review"] = {
        "status": "approved",
        "reviewer": "independent-reviewer",
        "candidate_commit": primary.CANDIDATE,
        "review_sha256": "d" * 64,
    }
    decision = primary.verify(value)
    audit = independent.independent_audit(value)
    assert decision["machine_release_ready"] is True
    assert audit["machine_release_ready"] is True
    assert decision["release_authorized"] is False
    assert audit["release_authorized"] is False

