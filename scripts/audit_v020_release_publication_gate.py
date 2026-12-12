#!/usr/bin/env python3
"""Independent, zero-production-import audit of the v0.2.0 release gate."""
from __future__ import annotations

import hashlib
import itertools
import json
import re
from pathlib import Path

EXTERNAL_COMMIT = "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"
EXTERNAL_MANUSCRIPT = (
    "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
)

RESULT = Path("results/v020_release_publication_gate/results.json")
WORKFLOWS = Path(".github/workflows")
LEGACY_WORKFLOW = WORKFLOWS / "publish-v0.2.0.yml"
CURRENT_WORKFLOW = WORKFLOWS / "release.yml"
OUT = Path("results/v020_release_publication_gate/audit.json")
PUBLICATION_MUTATIONS = {
    "GitHub CLI release mutation": re.compile(
        r"\bgh\s+release\s+(?:create|delete|edit|upload)\b"
    ),
    "Git tag creation": re.compile(r"\bgit\s+tag\b"),
    "Git tag push": re.compile(
        r"\bgit\s+push\b[^\n]*(?:refs/tags|--tags\b|\$(?:\{)?(?:TAG|RELEASE_TAG))"
    ),
    "GitHub release/ref API mutation": re.compile(
        r"\bgh\s+api\b"
        r"(?=[^\n]*(?:/releases|/git/(?:refs|tags)))"
        r"(?=[^\n]*(?:--method\s+(?:POST|PUT|PATCH|DELETE)\b|-[XfF]\b))"
        r"[^\n]*"
    ),
    "third-party release action": re.compile(
        r"(?:actions/create-release|softprops/action-gh-release|"
        r"ncipollo/release-action|svenstaro/upload-release-action|"
        r"marvinpinto/action-automatic-releases)@"
    ),
}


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


def unauthorized_publication_paths() -> list[dict[str, str]]:
    findings = []
    paths = set(WORKFLOWS.glob("*.yml")) | set(WORKFLOWS.glob("*.yaml"))
    for path in sorted(paths):
        if path == CURRENT_WORKFLOW:
            continue
        text = path.read_text(encoding="utf-8")
        for label, pattern in PUBLICATION_MUTATIONS.items():
            if pattern.search(text):
                findings.append({"workflow": path.name, "mutation": label})
    return findings


def main() -> None:
    result_bytes = RESULT.read_bytes()
    result = json.loads(result_bytes)
    workflow = CURRENT_WORKFLOW.read_text(encoding="utf-8")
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
    authorization_calls = {
        "signed_review": workflow.index("verify-signed-review-receipt"),
        "governance": workflow.index("verify-review-governance-authorization"),
        "owner": workflow.index("verify-owner-release-authorization"),
    }
    first_mutation = min(
        workflow.index("Create annotated tag"),
        workflow.index("Create or repair draft GitHub Release"),
    )
    call_assets = workflow.index("verify_mainline_release_publication.py assets")
    publish = workflow.index('gh release edit "$TAG" --draft=false')
    unauthorized = unauthorized_publication_paths()
    current_path = {
        "legacy_workflow_absent": not LEGACY_WORKFLOW.exists(),
        "sole_mutation_workflow": "release.yml" if not unauthorized else None,
        "unauthorized_mutation_workflows": unauthorized,
        "protected_environment": "environment: agnxiv-release" in workflow,
        "authorization_chain_before_mutation": (
            max(authorization_calls.values()) < first_mutation
        ),
        "downloaded_asset_gate_before_publication": call_assets < publish,
    }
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
        and all(external_semantics.values())
        and all(
            value is True
            for key, value in current_path.items()
            if key
            in {
                "legacy_workflow_absent",
                "protected_environment",
                "authorization_chain_before_mutation",
                "downloaded_asset_gate_before_publication",
            }
        )
        and current_path["sole_mutation_workflow"] == "release.yml"
        and current_path["unauthorized_mutation_workflows"] == []
    )
    report = {
        "schema": "agnxiv.release-publication-gate-audit/2",
        "production_imports": 0,
        "independent_method": (
            "Historical Boolean state enumeration plus current whole-workflow "
            "publication-mutation and authorization-order audit"
        ),
        "historical_gate": {
            "results_sha256": hashlib.sha256(result_bytes).hexdigest(),
            "preflight_cases_recomputed": preflight,
            "postdraft_cases_recomputed": assets,
            "external_semantics": external_semantics,
            "status": "preserved evidence; legacy mutation workflow retired",
        },
        "current_publication_path": current_path,
        "passed": passed,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()


