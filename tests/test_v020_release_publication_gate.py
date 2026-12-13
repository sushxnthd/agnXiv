import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "results/v020_release_publication_gate/results.json"
AUDIT = ROOT / "results/v020_release_publication_gate/audit.json"


def test_v020_release_publication_gate_has_zero_false_passes():
    subprocess.run(
        [
            sys.executable,
            "scripts/verify_v020_release_publication_gate.py",
            "matrix",
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, "scripts/audit_v020_release_publication_gate.py"],
        cwd=ROOT,
        check=True,
    )
    result = json.loads(RESULT.read_text())
    audit = json.loads(AUDIT.read_text())

    assert result["overall_passed"] is True
    assert result["preflight"] == {
        "accepted_controls": 3,
        "false_passes": 0,
        "false_rejects": 0,
        "rejected_cases": 61,
        "total_cases": 64,
    }
    assert result["postdraft_assets"] == {
        "accepted_controls": 1,
        "false_passes": 0,
        "false_rejects": 0,
        "rejected_cases": 16383,
        "total_cases": 16384,
    }
    assert audit["passed"] is True
    assert audit["production_imports"] == 0
    assert audit["schema"] == "agnxiv.release-publication-gate-audit/2"
    assert audit["historical_gate"]["external_semantics"] == {
        "definitive_verdict_attack_rejected": True,
        "identity_substitution_attack_rejected": True,
        "safe_control_accepted": True,
    }
    assert audit["current_publication_path"] == {
        "authorization_chain_before_mutation": True,
        "downloaded_asset_gate_before_publication": True,
        "legacy_workflow_absent": True,
        "protected_environment": True,
        "sole_mutation_workflow": "release.yml",
        "unauthorized_mutation_workflows": [],
    }


def test_external_audit_semantic_false_pass_is_rejected(tmp_path):
    import hashlib
    import importlib.util

    script = ROOT / "scripts/verify_v020_release_publication_gate.py"
    spec = importlib.util.spec_from_file_location("publication_gate", script)
    assert spec and spec.loader
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)

    candidate = "a" * 40
    metadata_path, manifest_path, asset_dir = gate.valid_fixture(
        tmp_path, candidate, "v0.2.0"
    )
    external_path = asset_dir / "agnxiv-v0.2.0-external-audit.json"
    external = json.loads(external_path.read_text())
    external["result"]["bundle"]["record"]["verdict"] = "VERIFIED"
    external_path.write_text(json.dumps(external, sort_keys=True))

    manifest = json.loads(manifest_path.read_text())
    for item in manifest["artifacts"]:
        if item["name"] == external_path.name:
            item["size"] = external_path.stat().st_size
            item["sha256"] = hashlib.sha256(external_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, sort_keys=True))
    metadata = json.loads(metadata_path.read_text())
    for item in metadata:
        if item["name"] == external_path.name:
            item["size"] = external_path.stat().st_size
        if item["name"] == manifest_path.name:
            item["size"] = manifest_path.stat().st_size
    metadata_path.write_text(json.dumps(metadata))

    try:
        gate.authorize_assets(
            candidate_commit=candidate,
            tag="v0.2.0",
            asset_metadata_path=metadata_path,
            download_dir=asset_dir,
        )
    except gate.GateError as error:
        assert "final verdict is not conservative abstention" in str(error)
    else:
        raise AssertionError("semantic false pass was accepted")


