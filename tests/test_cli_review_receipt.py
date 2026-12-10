from __future__ import annotations

import gzip
import json
from pathlib import Path

from typer.testing import CliRunner

from agnxiv.cli import app

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / "results/v020_security_review_handoff/handoff.json"
STRESS = ROOT / "results/v020_security_review_handoff/stress.json.gz"
runner = CliRunner()


def control_receipt() -> dict:
    return json.loads(gzip.decompress(STRESS.read_bytes()))["controls"][0]["receipt"]


def test_cli_accepts_valid_control_without_release_authority(tmp_path: Path) -> None:
    receipt = tmp_path / "receipt.json"
    output = tmp_path / "decision.json"
    receipt.write_text(json.dumps(control_receipt()))
    result = runner.invoke(
        app, ["verify-review-receipt", str(HANDOFF), str(receipt), "--output", str(output)]
    )
    assert result.exit_code == 0, result.output
    decision = json.loads(output.read_text())
    assert decision["receipt_structurally_accepted"] is True
    assert decision["release_authorized"] is False


def test_cli_rejects_mutation_and_exports_failure(tmp_path: Path) -> None:
    receipt_value = control_receipt()
    receipt_value["release_authorized"] = True
    receipt = tmp_path / "receipt.json"
    output = tmp_path / "decision.json"
    receipt.write_text(json.dumps(receipt_value))
    result = runner.invoke(
        app, ["verify-review-receipt", str(HANDOFF), str(receipt), "--output", str(output)]
    )
    assert result.exit_code == 2
    decision = json.loads(output.read_text())
    assert decision["receipt_structurally_accepted"] is False
    assert decision["release_authorized"] is False


def test_cli_rejects_malformed_json_atomically(tmp_path: Path) -> None:
    receipt = tmp_path / "receipt.json"
    output = tmp_path / "decision.json"
    receipt.write_text("{")
    result = runner.invoke(
        app, ["verify-review-receipt", str(HANDOFF), str(receipt), "--output", str(output)]
    )
    assert result.exit_code == 2
    assert json.loads(output.read_text())["release_authorized"] is False
    assert not (tmp_path / ".decision.json.tmp").exists()


def test_cli_refuses_to_overwrite_decision(tmp_path: Path) -> None:
    receipt = tmp_path / "receipt.json"
    output = tmp_path / "decision.json"
    receipt.write_text(json.dumps(control_receipt()))
    output.write_text("sentinel")
    result = runner.invoke(
        app, ["verify-review-receipt", str(HANDOFF), str(receipt), "--output", str(output)]
    )
    assert result.exit_code != 0
    assert output.read_text() == "sentinel"
