import ast
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).parents[1]


def load(name: str):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PRIMARY = load("verify_v020_exact_head_release_closure")


def fixture() -> dict:
    return json.loads(
        (ROOT / "results/v020_exact_head_release_closure/input.json").read_text()
    )


def test_exact_head_is_machine_ready_but_not_release_authorized() -> None:
    result = PRIMARY.verify(fixture())
    assert result["machine_release_ready"] is True
    assert result["release_authorized"] is False
    assert result["workflow_successes"] == 17
    assert result["artifact_bytes_verified"] == 3
    assert result["final_scientific_verdict"] == "UNABLE_TO_VERIFY"
    assert result["publication_blockers"] == [
        "independent_human_security_review_pending",
        "real_governance_authorization_pending",
        "real_owner_release_authorization_pending",
    ]


def test_false_positive_external_verdict_is_rejected() -> None:
    value = fixture()
    value["fresh_review_bundle"]["final_verdict"] = "VERIFIED"
    try:
        PRIMARY.verify(value)
    except PRIMARY.ClosureError:
        return
    raise AssertionError("unsafe external verdict was accepted")


def test_artifact_digest_mismatch_is_rejected() -> None:
    value = fixture()
    value["artifacts"][0]["downloaded_sha256"] = "0" * 64
    try:
        PRIMARY.verify(value)
    except PRIMARY.ClosureError:
        return
    raise AssertionError("artifact digest mismatch was accepted")


def test_independent_checker_has_no_optimizable_assertions() -> None:
    tree = ast.parse(
        (ROOT / "scripts/audit_v020_exact_head_release_closure.py").read_text()
    )
    assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))
