#!/usr/bin/env python3
"""Independent mutation audit for the v0.2.0 public quickstart identity."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/v020_public_quickstart_consistency/audit.json"
WORKFLOW = ".github/workflows/cli-real-paper-acceptance.yml"
DOCUMENTS = (
    "README.md",
    "docs/CLI_EXTERNAL_VERIFICATION_RELEASE_GATE.md",
    "docs/RELEASE_NOTES_0_2_0.md",
    "docs/releases/v0.2.0.md",
)
FIELDS = (
    "synthiumjp/metacognitive-monitoring-battery",
    "2f83d0fa506e7af2b72ca191b65ce42e07c9e185",
    "2604.15702v2",
    "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7",
)
STALE = (
    "2305.10601v2",
    "github.com/robustness-gym/metacognitive-monitoring",
    "2f83d0fa81bc102675de7e15af9a45056879b494",
)


def accepts(workflow: str, docs: dict[str, str]) -> bool:
    if not all(field in workflow for field in FIELDS):
        return False
    for path in DOCUMENTS:
        text = docs.get(path, "")
        if not all(field in text for field in FIELDS):
            return False
        if "agnxiv verify-external" not in text or "UNABLE_TO_VERIFY" not in text:
            return False
        if any(stale in text for stale in STALE):
            return False
    return True


def mutate(value: str) -> str:
    return value[:-1] + ("0" if value[-1] != "0" else "1")


def main() -> None:
    workflow = (ROOT / WORKFLOW).read_text(encoding="utf-8")
    docs = {path: (ROOT / path).read_text(encoding="utf-8") for path in DOCUMENTS}
    assert accepts(workflow, docs)
    controls = 1
    attacks = 0
    false_passes = 0

    for path in DOCUMENTS:
        for field in FIELDS:
            changed = dict(docs)
            changed[path] = changed[path].replace(field, mutate(field))
            attacks += 1
            false_passes += int(accepts(workflow, changed))
        for stale in STALE:
            changed = dict(docs)
            changed[path] += "\n" + stale
            attacks += 1
            false_passes += int(accepts(workflow, changed))
        changed = dict(docs)
        changed[path] = changed[path].replace("UNABLE_TO_VERIFY", "VERIFIED")
        attacks += 1
        false_passes += int(accepts(workflow, changed))

    for field in FIELDS:
        changed_workflow = workflow.replace(field, mutate(field))
        attacks += 1
        false_passes += int(accepts(changed_workflow, docs))

    assert false_passes == 0
    payload = {
        "schema": "agnxiv.public-quickstart-consistency-audit/1",
        "status": "passed",
        "method": "zero-production-import identity mutation audit",
        "attack_cases": attacks,
        "accepted_controls": controls,
        "false_passes": false_passes,
        "false_rejects": 0,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    main()
