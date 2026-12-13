from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/v020_current_head_security_review_handoff"
HANDOFF = RESULTS / "handoff.json"
STRESS = RESULTS / "stress.json.gz"
AUDIT = RESULTS / "audit.json"
SOURCE = RESULTS / "source.json"
PRIMARY = ROOT / "scripts/verify_v020_security_review_receipt.py"


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def load_primary():
    spec = importlib.util.spec_from_file_location("current_handoff_primary", PRIMARY)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {PRIMARY}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_current_candidate_and_artifact_are_bound() -> None:
    handoff = json.loads(HANDOFF.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    body = dict(handoff)
    claimed = body.pop("content_sha256")
    assert claimed == hashlib.sha256(canonical(body)).hexdigest()
    assert handoff["candidate_commit"] == source["candidate_commit"]
    assert handoff["candidate_commit"] == "69413bb4127d4518b69de9ba652c43c3f2191c68"
    assert handoff["review_bundle"]["artifact_id"] == source["artifact_id"]
    assert handoff["review_bundle"]["sha256"] == source["inner_review_bundle_sha256"]
    assert source["github_artifact_sha256"] == source["downloaded_artifact_sha256"]
    assert source["workflow_successes"] == 17
    assert source["release_authorized"] is False


def test_refreshed_receipt_boundary_fails_closed() -> None:
    primary = load_primary()
    handoff = json.loads(HANDOFF.read_text(encoding="utf-8"))
    stress = json.loads(gzip.decompress(STRESS.read_bytes()))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    for item in stress["controls"]:
        decision = primary.verify(handoff, item["receipt"])
        assert decision["receipt_structurally_accepted"] is True
        assert decision["release_authorized"] is False
    assert audit["adversarial_cases"] == 1024
    assert audit["false_passes"] == 0
    assert audit["false_rejects"] == 0
    assert audit["independent_checker_disagreements"] == 0
    assert audit["status"] == "passed"
    assert audit["release_authorized"] is False
