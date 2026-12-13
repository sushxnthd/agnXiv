from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "scripts/verify_v020_post_repair_head_closure.py"
AUDIT = ROOT / "scripts/audit_v020_post_repair_head_closure.py"
INPUT = ROOT / "results/v020_post_repair_head_closure/input.json"
DECISION = ROOT / "results/v020_post_repair_head_closure/decision.json"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_post_repair_head_is_machine_ready_but_not_authorized() -> None:
    primary = load(PRIMARY, "post_repair_primary")
    observed = primary.verify(json.loads(INPUT.read_text(encoding="utf-8")))
    assert observed == json.loads(DECISION.read_text(encoding="utf-8"))
    assert observed["machine_release_ready"] is True
    assert observed["release_authorized"] is False
    assert observed["publication_blockers"] == [
        "independent_human_security_review_pending",
        "real_governance_authorization_pending",
        "real_owner_release_authorization_pending",
    ]


def test_post_repair_checkers_have_no_optimizable_asserts() -> None:
    for path in (PRIMARY, AUDIT):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))
