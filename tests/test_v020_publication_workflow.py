from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_release_contract():
    path = ROOT / "scripts/check_release_contract.py"
    spec = importlib.util.spec_from_file_location("release_contract", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_legacy_publication_bypass_is_absent_and_release_notes_are_bounded():
    assert not (ROOT / ".github/workflows/publish-v0.2.0.yml").exists()
    notes = (ROOT / "docs/RELEASE_NOTES_0_2_0.md").read_text(encoding="utf-8")

    assert "releases/download/v0.2.0/agnxiv-0.2.0-py3-none-any.whl" in notes
    assert "agnxiv doctor" in notes
    assert "agnxiv verify-external" in notes
    assert "UNABLE_TO_VERIFY" in notes
    assert "does not claim PyPI publication" in " ".join(notes.split())


def test_release_contract_rejects_a_second_publication_path(tmp_path: Path) -> None:
    contract = _load_release_contract()
    workflows = tmp_path / ".github/workflows"
    workflows.mkdir(parents=True)
    (workflows / "release.yml").write_text("name: protected\n", encoding="utf-8")
    cases = {
        "GitHub CLI release mutation": "gh release edit v0.2.0 --draft=false",
        "Git tag creation": "git tag -a v0.2.0 -m release",
        "Git tag push": 'git push origin "$TAG"',
        "GitHub release/ref API mutation": (
            "gh api --method POST repos/example/project/git/refs -f ref=refs/tags/v0.2.0"
        ),
        "third-party release action": "uses: softprops/action-gh-release@abc123",
    }
    rogue = workflows / "rogue.yaml"
    for label, command in cases.items():
        rogue.write_text(f"name: rogue\nsteps:\n  - run: {command}\n", encoding="utf-8")
        failures = contract.unauthorized_publication_workflow_failures(workflows)
        assert failures == [f"rogue.yaml: unauthorized {label}"]


def test_current_workflows_have_one_publication_path() -> None:
    contract = _load_release_contract()
    assert contract.unauthorized_publication_workflow_failures(
        ROOT / ".github/workflows"
    ) == []
