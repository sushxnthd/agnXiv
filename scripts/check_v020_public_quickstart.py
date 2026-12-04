#!/usr/bin/env python3
"""Fail closed when release-facing quickstarts drift from hosted acceptance."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/v020_public_quickstart_consistency/results.json"

CANONICAL = {
    "repository": "synthiumjp/metacognitive-monitoring-battery",
    "repository_ref": "2f83d0fa506e7af2b72ca191b65ce42e07c9e185",
    "arxiv_id": "2604.15702v2",
    "manuscript_sha256": "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7",
}
WORKFLOW = ".github/workflows/cli-real-paper-acceptance.yml"
DOCUMENTS = (
    "README.md",
    "docs/CLI_EXTERNAL_VERIFICATION_RELEASE_GATE.md",
    "docs/RELEASE_NOTES_0_2_0.md",
    "docs/releases/v0.2.0.md",
)
STALE = (
    "2305.10601v2",
    "github.com/robustness-gym/metacognitive-monitoring",
    "2f83d0fa81bc102675de7e15af9a45056879b494",
)


def validate_texts(workflow: str, documents: dict[str, str]) -> dict[str, object]:
    errors: list[str] = []
    for label, value in CANONICAL.items():
        if value not in workflow:
            errors.append(f"workflow missing canonical {label}")
    for path in DOCUMENTS:
        text = documents.get(path, "")
        if not text:
            errors.append(f"missing document: {path}")
            continue
        if "agnxiv verify-external" not in text:
            errors.append(f"{path}: missing public verify-external command")
        for label, value in CANONICAL.items():
            if value not in text:
                errors.append(f"{path}: missing canonical {label}")
        if "UNABLE_TO_VERIFY" not in text:
            errors.append(f"{path}: missing bounded final verdict")
        for stale in STALE:
            if stale in text:
                errors.append(f"{path}: stale identity {stale}")
    return {"passed": not errors, "errors": errors}


def main() -> None:
    workflow = (ROOT / WORKFLOW).read_text(encoding="utf-8")
    documents = {
        path: (ROOT / path).read_text(encoding="utf-8")
        for path in DOCUMENTS
    }
    verdict = validate_texts(workflow, documents)
    payload = {
        "schema": "agnxiv.public-quickstart-consistency/1",
        "status": "passed" if verdict["passed"] else "failed",
        "protocol_commit": "1eaeea247383ab5fee93dbdecd6d22033658891e",
        "canonical": CANONICAL,
        "workflow": WORKFLOW,
        "documents": list(DOCUMENTS),
        "errors": verdict["errors"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(payload, sort_keys=True))
    if not verdict["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
