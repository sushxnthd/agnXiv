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


def prepare_args(tmp_path: Path) -> tuple[list[str], Path]:
    findings = tmp_path / "findings.txt"
    output = tmp_path / "receipt.json"
    findings.write_text("No blocking findings in the reviewed scope.\n")
    handoff = json.loads(HANDOFF.read_text())
    args = [
        "prepare-review-receipt",
        str(HANDOFF),
        "--reviewer", "External Reviewer",
        "--decision", "approved",
        "--findings-file", str(findings),
    ]
    for item in handoff["scope"]:
        args.extend(["--reviewed-artifact", item["path"]])
    args.extend([
        "--output", str(output),
        "--confirm-independent",
        "--confirm-all-required-attack-classes",
    ])
    return args, output


def test_cli_prepares_exact_valid_receipt_without_release_authority(tmp_path: Path) -> None:
    args, output = prepare_args(tmp_path)
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    receipt = json.loads(output.read_text())
    handoff = json.loads(HANDOFF.read_text())
    assert set(receipt["attack_classes"]) == set(handoff["required_attack_classes"])
    assert receipt["candidate_commit"] == handoff["candidate_commit"]
    assert "release_authorized" not in receipt

    decision = tmp_path / "decision.json"
    verify = runner.invoke(
        app, ["verify-review-receipt", str(HANDOFF), str(output), "--output", str(decision)]
    )
    assert verify.exit_code == 0, verify.output
    assert json.loads(decision.read_text())["release_authorized"] is False


def test_cli_preparation_requires_both_explicit_confirmations(tmp_path: Path) -> None:
    args, output = prepare_args(tmp_path)
    args.remove("--confirm-independent")
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert not output.exists()
    assert "independence confirmation required" in result.output


def test_cli_preparation_rejects_unknown_artifact_atomically(tmp_path: Path) -> None:
    args, output = prepare_args(tmp_path)
    artifact_index = args.index("--reviewed-artifact") + 1
    args[artifact_index] = "../outside.txt"
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert not output.exists()
    assert not (tmp_path / ".receipt.json.tmp").exists()


def test_cli_preparation_refuses_to_overwrite_receipt(tmp_path: Path) -> None:
    args, output = prepare_args(tmp_path)
    output.write_text("sentinel")
    result = runner.invoke(app, args)
    assert result.exit_code != 0
    assert output.read_text() == "sentinel"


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
