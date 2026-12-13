#!/usr/bin/env python3
"""Generate the frozen 1,024-case security-review handoff stress corpus."""
from __future__ import annotations

import argparse
import copy
import gzip
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "scripts/verify_v020_security_review_receipt.py"


def load_primary():
    spec = importlib.util.spec_from_file_location("review_receipt_primary", PRIMARY)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load primary verifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def control(handoff: dict, decision: str) -> dict:
    return {
        "schema": "agnxiv.independent-security-review-receipt/1",
        "candidate_commit": handoff["candidate_commit"],
        "handoff_content_sha256": handoff["content_sha256"],
        "review_bundle_sha256": handoff["review_bundle"]["sha256"],
        "reviewer": "independent-reviewer@example.invalid",
        "independent": True,
        "decision": decision,
        "attack_classes": handoff["required_attack_classes"],
        "reviewed_artifacts": [item["path"] for item in handoff["scope"]],
        "findings": "Structural control only; not a completed human review.",
    }


def mutate(base: dict, index: int) -> tuple[str, dict]:
    value = copy.deepcopy(base)
    bad40 = f"{index:040x}"[-40:]
    bad64 = f"{index:064x}"[-64:]
    family = index % 16
    names = (
        "candidate", "handoff_digest", "bundle_digest", "missing_attack", "duplicate_attack",
        "unknown_attack", "blank_reviewer", "reviewer_type", "independence", "decision",
        "schema", "empty_artifacts", "duplicate_artifact", "path_traversal", "blank_findings",
        "authorization_injection",
    )
    if family == 0: value["candidate_commit"] = bad40
    elif family == 1: value["handoff_content_sha256"] = bad64
    elif family == 2: value["review_bundle_sha256"] = bad64
    elif family == 3: value["attack_classes"] = value["attack_classes"][:-1]
    elif family == 4: value["attack_classes"].append(value["attack_classes"][0])
    elif family == 5: value["attack_classes"][0] = f"unknown-{index}"
    elif family == 6: value["reviewer"] = " "
    elif family == 7: value["reviewer"] = index
    elif family == 8: value["independent"] = False
    elif family == 9: value["decision"] = f"publish-{index}"
    elif family == 10: value["schema"] = f"agnxiv.independent-security-review-receipt/{index + 2}"
    elif family == 11: value["reviewed_artifacts"] = []
    elif family == 12: value["reviewed_artifacts"].append(value["reviewed_artifacts"][0])
    elif family == 13: value["reviewed_artifacts"] = [f"../escape-{index}"]
    elif family == 14: value["findings"] = "\t"
    else: value["release_authorized"] = True
    return names[family], value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    handoff = json.loads(args.handoff.read_text())
    primary = load_primary()
    records = []
    false_passes = 0
    for index in range(1024):
        family, receipt = mutate(control(handoff, "approved"), index)
        accepted = True
        error = None
        try:
            primary.verify(handoff, receipt)
        except primary.ReceiptError as exc:
            accepted = False
            error = str(exc)
        false_passes += int(accepted)
        records.append({"case": index, "family": family, "expected": False, "accepted": accepted, "error": error, "receipt": receipt})
    controls = []
    for decision in ("approved", "changes_required"):
        receipt = control(handoff, decision)
        result = primary.verify(handoff, receipt)
        controls.append({"decision": decision, "expected": True, "accepted": True, "receipt": receipt, "result": result})
    payload = {"schema": "agnxiv.security-review-handoff-stress/1", "cases": records, "controls": controls}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    serialized = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode()
    if args.output.suffix == ".gz":
        with gzip.GzipFile(filename="", mode="wb", fileobj=args.output.open("wb"), mtime=0) as stream:
            stream.write(serialized)
    else:
        args.output.write_bytes(serialized)

    temp_receipt = args.output.parent / "control-receipt.json"
    normal = args.output.parent / "normal-decision.json"
    optimized = args.output.parent / "optimized-decision.json"
    temp_receipt.write_text(json.dumps(controls[0]["receipt"], indent=2, sort_keys=True) + "\n")
    command = [str(PRIMARY), str(args.handoff), str(temp_receipt), "--output"]
    subprocess.run([sys.executable, *command, str(normal)], check=True, capture_output=True)
    subprocess.run([sys.executable, "-O", *command, str(optimized)], check=True, capture_output=True)
    optimized_equal = normal.read_bytes() == optimized.read_bytes()
    for path in (temp_receipt, normal, optimized): path.unlink()
    print(json.dumps({"cases": len(records), "false_passes": false_passes, "controls": 2, "optimized_equal": optimized_equal}, sort_keys=True))
    return 0 if false_passes == 0 and optimized_equal else 1


if __name__ == "__main__":
    raise SystemExit(main())
