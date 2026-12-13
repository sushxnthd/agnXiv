from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    path = ROOT / "scripts/check_v020_public_quickstart.py"
    spec = importlib.util.spec_from_file_location("quickstart_gate", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = load()


def valid_inputs():
    workflow = "\n".join(gate.CANONICAL.values())
    doc = (
        "agnxiv verify-external\n"
        + "\n".join(gate.CANONICAL.values())
        + "\nUNABLE_TO_VERIFY\n"
    )
    return workflow, {path: doc for path in gate.DOCUMENTS}


def test_valid_canonical_example_passes():
    workflow, docs = valid_inputs()
    assert gate.validate_texts(workflow, docs)["passed"]


def test_each_identity_mutation_fails_closed():
    workflow, docs = valid_inputs()
    for path in gate.DOCUMENTS:
        for value in gate.CANONICAL.values():
            changed = dict(docs)
            mutation = value[:-1] + ("0" if value[-1] != "0" else "1")
            changed[path] = changed[path].replace(value, mutation)
            assert not gate.validate_texts(workflow, changed)["passed"]


def test_stale_candidate_identity_fails_closed():
    workflow, docs = valid_inputs()
    for stale in gate.STALE:
        changed = dict(docs)
        changed[gate.DOCUMENTS[-1]] += stale
        assert not gate.validate_texts(workflow, changed)["passed"]


def test_missing_bounded_verdict_fails_closed():
    workflow, docs = valid_inputs()
    changed = dict(docs)
    changed[gate.DOCUMENTS[0]] = changed[gate.DOCUMENTS[0]].replace(
        "UNABLE_TO_VERIFY", "VERIFIED"
    )
    assert not gate.validate_texts(workflow, changed)["passed"]
