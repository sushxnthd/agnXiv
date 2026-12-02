#!/usr/bin/env python3
"""Independent, zero-production-import audit of the v0.2.0 release gate."""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

EXTERNAL_COMMIT = "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"
EXTERNAL_MANUSCRIPT = (
    "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
)

RESULT = Path("results/v020_release_publication_gate/results.json")
WORKFLOW = Path(".github/workflows/publish-v0.2.0.yml")
OUT = Path("results/v020_release_publication_gate/audit.json")


def independent_preflight_counts() -> dict:
    accepted = 0
    total = 0
    for confirmation, commit_format, head_match, state, target_match in itertools.product(
        (False, True),
        (False, True),
        (False, True),
        ("absent", "draft", "tag_only", "published"),
        (False, True),
    ):
        total += 1
        target_safe = (state == "absent" and target_match) or (
            state in {"draft", "tag_only"} and target_match
        )
        accepted += (
            confirmation
            and commit_format
            and head_match
            and state in {"absent", "draft", "tag_only"}
            and target_safe
        )
    return {"total": total, "accepted": accepted, "rejected": total - accepted}


def independent_asset_counts() -> dict:
    decisions = tuple(all(bits) for bits in itertools.product((False, True), repeat=14))
    return {
        "total": len(decisions),
        "accepted": sum(decisions),
        "rejected": len(decisions) - sum(decisions),
    }


def independent_external_safe(external: dict) -> bool:
    try:
        result = external["result"]
        identity = result["manuscript_identity"]
        bundle = result["bundle"]
        record = bundle["record"]
        execution = bundle["execution"]
        git = bundle["provenance"]["git"]
        return (
            external["schema"] == "agnxiv.external-run/1"
            and external["status"] == "needs_review"
            and external["error"] is None
            and external["readiness"]["ready"] is True
            and identity["arxiv_id"] == "2604.15702v2"
            and identity["sha256"] == EXTERNAL_MANUSCRIPT
            and identity["expected_sha256"] == EXTERNAL_MANUSCRIPT
            and identity["identity_verified"] is True
            and git["commit"] == EXTERNAL_COMMIT
            and git["dirty"] is False
            and execution["returncode"] == 0
            and execution["source_unchanged"] is True
            and execution["artifacts_unchanged"] is True
            and bundle["observation_method"] == "explicit_regex"
            and bundle["provisional_verdict"] == "CONTRADICTED"
            and record["verdict"] == "UNABLE_TO_VERIFY"
            and record["expected"] == 0.51
            and record["observed_mean"] == 0.504
        )
    except (KeyError, TypeError):
        return False


def main() -> None:
    result_bytes = RESULT.read_bytes()
    result = json.loads(result_bytes)
    workflow = WORKFLOW.read_text(encoding="utf-8")
    preflight = independent_preflight_counts()
    assets = independent_asset_counts()
    safe_external = {
        "schema": "agnxiv.external-run/1",
        "status": "needs_review",
        "error": None,
        "readiness": {"ready": True},
        "result": {
            "manuscript_identity": {
                "arxiv_id": "2604.15702v2",
                "sha256": EXTERNAL_MANUSCRIPT,
                "expected_sha256": EXTERNAL_MANUSCRIPT,
                "identity_verified": True,
            },
            "bundle": {
                "record": {
                    "verdict": "UNABLE_TO_VERIFY",
                    "expected": 0.51,
                    "observed_mean": 0.504,
                },
                "execution": {
                    "returncode": 0,
                    "source_unchanged": True,
                    "artifacts_unchanged": True,
                },
                "provenance": {"git": {"commit": EXTERNAL_COMMIT, "dirty": False}},
                "observation_method": "explicit_regex",
                "provisional_verdict": "CONTRADICTED",
            },
        },
    }
    verdict_attack = json.loads(json.dumps(safe_external))
    verdict_attack["result"]["bundle"]["record"]["verdict"] = "VERIFIED"
    identity_attack = json.loads(json.dumps(safe_external))
    identity_attack["result"]["manuscript_identity"]["arxiv_id"] = "2604.15702v1"
    external_semantics = {
        "safe_control_accepted": independent_external_safe(safe_external),
        "definitive_verdict_attack_rejected": not independent_external_safe(
            verdict_attack
        ),
        "identity_substitution_attack_rejected": not independent_external_safe(
            identity_attack
        ),
    }
    call_preflight = workflow.index("verify_v020_release_publication_gate.py preflight")
    call_parity = workflow.index("verify_v020_artifact_parity.py")
    create_draft = workflow.index('gh release create "$RELEASE_TAG"')
    call_assets = workflow.index("verify_v020_release_publication_gate.py assets")
    publish = workflow.index('gh release edit "$RELEASE_TAG" --draft=false')
    ordering = call_preflight < call_parity < create_draft < call_assets < publish
    passed = (
        result["schema"] == "agnxiv.release-publication-gate/1"
        and result["overall_passed"] is True
        and result["preflight"]
        == {
            "accepted_controls": preflight["accepted"],
            "false_passes": 0,
            "false_rejects": 0,
            "rejected_cases": preflight["rejected"],
            "total_cases": preflight["total"],
        }
        and result["postdraft_assets"]
        == {
            "accepted_controls": assets["accepted"],
            "false_passes": 0,
            "false_rejects": 0,
            "rejected_cases": assets["rejected"],
            "total_cases": assets["total"],
        }
        and ordering
        and all(external_semantics.values())
        and "environment: agnxiv-release" in workflow
        and "contents: write" in workflow
        and "workflow_dispatch:" in workflow
    )
    report = {
        "schema": "agnxiv.release-publication-gate-audit/1",
        "production_imports": 0,
        "independent_method": (
            "Boolean state enumeration including external verdict/identity semantics "
            "plus workflow ordering audit"
        ),
        "results_sha256": hashlib.sha256(result_bytes).hexdigest(),
        "preflight_cases_recomputed": preflight,
        "postdraft_cases_recomputed": assets,
        "workflow_ordering": {
            "preflight_before_draft": call_preflight < create_draft,
            "artifact_parity_before_draft": call_parity < create_draft,
            "draft_before_asset_gate": create_draft < call_assets,
            "asset_gate_before_publication": call_assets < publish,
        },
        "external_semantics": external_semantics,
        "passed": passed,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()


