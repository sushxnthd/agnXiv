from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts/audit_v020_current_head_bytes.py"


def load_auditor():
    spec = importlib.util.spec_from_file_location("current_head_byte_auditor", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


auditor = load_auditor()


def test_auditor_has_no_optimizable_asserts() -> None:
    tree = ast.parse(SCRIPT.read_text())
    assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))


def test_explicit_check_survives_optimized_python() -> None:
    code = (
        "import importlib.util; "
        f"s=importlib.util.spec_from_file_location('a',{str(SCRIPT)!r}); "
        "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
        "m.require(False,'sentinel')"
    )
    run = subprocess.run(
        [sys.executable, "-O", "-c", code],
        check=False,
        capture_output=True,
        text=True,
    )
    assert run.returncode != 0
    assert "sentinel" in run.stderr


@pytest.mark.parametrize(
    "name", ["../escape", "/absolute", "a/../../escape", "folder/"]
)
def test_unsafe_archive_names_are_rejected(name: str) -> None:
    assert auditor.safe_name(name) is False


def test_duplicate_basenames_are_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("one/result.json", "{}")
        output.writestr("two/result.json", "{}")
    with pytest.raises(auditor.AuditError, match="duplicate member basename"):
        auditor.read_outer(archive, {"result.json"}, "fixture")


def test_member_set_is_exact(tmp_path: Path) -> None:
    archive = tmp_path / "extra.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("expected.json", "{}")
        output.writestr("unexpected.json", "{}")
    with pytest.raises(auditor.AuditError, match="unexpected member set"):
        auditor.read_outer(archive, {"expected.json"}, "fixture")
