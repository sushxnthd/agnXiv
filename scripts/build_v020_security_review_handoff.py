#!/usr/bin/env python3
"""Build a deterministic, commit-bound v0.2.0 security-review handoff."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPE = (
    "SECURITY.md",
    "docs/SECURITY_REVIEW.md",
    "docs/SANDBOX_OPS_HARDENING_2026-10-19.md",
    "docs/PRODUCTION_READINESS.md",
)
ATTACK_CLASSES = (
    "artifact-and-commit-binding",
    "callback-forgery-and-replay",
    "container-and-host-boundary",
    "dependency-installation-side-effects",
    "evidence-integrity-and-false-pass",
    "path-traversal-and-symlink-escape",
    "secret-and-credential-exposure",
    "workflow-supply-chain-drift",
)
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--review-artifact-id", type=int, required=True)
    parser.add_argument("--review-bundle-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.candidate):
        raise SystemExit("candidate must be a full lowercase Git commit")
    if args.review_artifact_id <= 0 or not HEX64.fullmatch(args.review_bundle_sha256):
        raise SystemExit("invalid review artifact metadata")

    scope = []
    for name in SCOPE:
        data = (ROOT / name).read_bytes()
        scope.append({"path": name, "sha256": digest(data), "bytes": len(data)})
    body = {
        "schema": "agnxiv.independent-security-review-handoff/1",
        "version": "0.2.0",
        "candidate_commit": args.candidate,
        "pull_request": 50,
        "review_bundle": {
            "artifact_id": args.review_artifact_id,
            "sha256": args.review_bundle_sha256,
            "expected_members": [
                "agnxiv-0.2.0-py3-none-any.whl",
                "agnxiv-0.2.0.tar.gz",
                "agnxiv-v0.2.0-artifact-parity.json",
                "agnxiv-v0.2.0-external-audit.json",
                "agnxiv-v0.2.0-release-manifest.json",
            ],
        },
        "scope": scope,
        "required_attack_classes": list(ATTACK_CLASSES),
        "residual_risk_questions": [
            "Can untrusted repository code escape the nested sandbox boundary?",
            "Can an ambiguous claim or corrupted evidence produce a false pass?",
            "Can a callback, artifact, workflow, or dependency be substituted or replayed?",
            "Can credentials or private artifacts reach untrusted execution?",
        ],
        "authorization": {
            "release_authorized": False,
            "blockers": [
                "independent_human_security_review_pending",
                "explicit_owner_release_authorization_required",
            ],
        },
    }
    packet = dict(body)
    packet["content_sha256"] = digest(canonical(body))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(packet, indent=2, sort_keys=True).encode() + b"\n")
    print(json.dumps({"output": str(args.output), "content_sha256": packet["content_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
