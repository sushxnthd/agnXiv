from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts/verify_mainline_release_publication.py"
    spec = importlib.util.spec_from_file_location("mainline_publication", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_mainline_publication_attack_matrix_has_zero_errors(tmp_path: Path) -> None:
    verifier = _load()
    output = tmp_path / "stress.json"
    result = verifier.run_attack_matrix(output)
    assert result["cases"] == 168
    assert result["attack_cases"] == 160
    assert result["valid_controls"] == 8
    assert result["false_passes"] == 0
    assert result["false_rejects"] == 0
    assert output.is_file()


def test_mainline_workflow_is_draft_first_recoverable_and_verified() -> None:
    workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert "environment: agnxiv-release" in workflow
    assert 'release_state="draft"' in workflow
    assert 'gh release create "$TAG"' in workflow
    assert "--draft" in workflow
    assert 'gh release upload "$TAG" --clobber' in workflow
    assert '"repos/$GITHUB_REPOSITORY/releases/${release_id}/assets"' in workflow
    assert '"repos/$GITHUB_REPOSITORY/releases/assets/${asset_id}"' in workflow
    assert 'raise SystemExit("unsafe release asset name")' in workflow
    assert 'raise SystemExit("duplicate release asset name")' in workflow
    assert 'raise SystemExit("invalid release asset id")' in workflow
    assert "verify_mainline_release_publication.py assets" in workflow
    assert "--asset-metadata /tmp/agnxiv-mainline-release-assets.json" in workflow
    assert "/tmp/agnxiv-mainline-released-assets" in workflow
    assert 'gh release edit "$TAG" --draft=false' in workflow


def test_mainline_workflow_publishes_only_after_downloaded_wheel_smoke() -> None:
    workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    verify_at = workflow.index("verify_mainline_release_publication.py assets")
    install_at = workflow.index("agnxiv-mainline-download-venv/bin/python -m pip install")
    publish_at = workflow.index('gh release edit "$TAG" --draft=false')
    assert verify_at < install_at < publish_at
