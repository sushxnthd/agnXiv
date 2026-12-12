#!/usr/bin/env python3
"""Primary-import-free independent checker for the review-handoff corpus."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def valid(handoff: dict, receipt: dict) -> bool:
    keys = {"schema", "candidate_commit", "handoff_content_sha256", "review_bundle_sha256", "reviewer", "independent", "decision", "attack_classes", "reviewed_artifacts", "findings"}
    body = dict(handoff)
    claimed = body.pop("content_sha256", None)
    if claimed != hashlib.sha256(canonical(body)).hexdigest() or set(receipt) != keys:
        return False
    allowed = {item.get("path") for item in handoff.get("scope", []) if isinstance(item, dict)}
    attacks = receipt.get("attack_classes")
    artifacts = receipt.get("reviewed_artifacts")
    return all((
        receipt.get("schema") == "agnxiv.independent-security-review-receipt/1",
        receipt.get("candidate_commit") == handoff.get("candidate_commit"),
        receipt.get("handoff_content_sha256") == claimed,
        receipt.get("review_bundle_sha256") == handoff.get("review_bundle", {}).get("sha256"),
        isinstance(receipt.get("reviewer"), str) and bool(receipt["reviewer"].strip()),
        receipt.get("independent") is True,
        receipt.get("decision") in {"approved", "changes_required"},
        isinstance(attacks, list) and len(attacks) == len(set(attacks)) and set(attacks) == set(handoff.get("required_attack_classes", [])),
        isinstance(artifacts, list) and bool(artifacts) and len(artifacts) == len(set(artifacts)) and set(artifacts) <= allowed,
        isinstance(receipt.get("findings"), str) and bool(receipt["findings"].strip()),
    ))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("handoff", type=Path)
    parser.add_argument("stress", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    handoff = json.loads(args.handoff.read_text())
    if args.stress.suffix == ".gz":
        stress = json.loads(gzip.decompress(args.stress.read_bytes()))
    else:
        stress = json.loads(args.stress.read_text())
    cases = stress["cases"]
    controls = stress["controls"]
    disagreements = sum(valid(handoff, item["receipt"]) != item["accepted"] for item in cases + controls)
    false_passes = sum(item["accepted"] and not item["expected"] for item in cases)
    false_rejects = sum(not item["accepted"] and item["expected"] for item in controls)
    families = Counter(item["family"] for item in cases)
    result = {
        "schema": "agnxiv.security-review-handoff-stress-audit/1",
        "adversarial_cases": len(cases),
        "families": dict(sorted(families.items())),
        "false_passes": false_passes,
        "valid_controls": len(controls),
        "false_rejects": false_rejects,
        "independent_checker_disagreements": disagreements,
        "release_authorized": False,
        "status": "passed" if len(cases) >= 1024 and false_passes == false_rejects == disagreements == 0 else "failed",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
