import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "results/v020_release_candidate_identity/results.json"
AUDIT = ROOT / "results/v020_release_candidate_identity/audit.json"


def test_release_candidate_identity_has_zero_false_passes():
    subprocess.run(
        [sys.executable, "scripts/verify_release_candidate_identity.py", "matrix"],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, "scripts/audit_release_candidate_identity.py"],
        cwd=ROOT,
        check=True,
    )

    result = json.loads(RESULT.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    expected = {
        "accepted_controls": 3,
        "false_passes": 0,
        "false_rejects": 0,
        "rejected_cases": 21,
        "total_cases": 24,
    }
    assert result["overall_passed"] is True
    assert {key: result[key] for key in expected} == expected
    assert audit["passed"] is True
    assert audit["production_imports"] == 0
    assert audit["event_matrix"] == expected
    assert all(audit["static_contract"].values())
