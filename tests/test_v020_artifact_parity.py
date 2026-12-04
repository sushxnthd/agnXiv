import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/verify_v020_artifact_parity.py"


def test_current_sdist_rebuilds_byte_identical_wheel(tmp_path):
    dist = tmp_path / "dist"
    environment = os.environ.copy()
    environment["SOURCE_DATE_EPOCH"] = "0"
    subprocess.run(
        [sys.executable, "-m", "build", "--no-isolation", "--sdist", "--wheel", "--outdir", str(dist)],
        cwd=ROOT,
        check=True,
        env=environment,
    )
    output = tmp_path / "parity.json"
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--sdist",
            str(dist / "agnxiv-0.2.0.tar.gz"),
            "--checkout-wheel",
            str(dist / "agnxiv-0.2.0-py3-none-any.whl"),
            "--commit",
            "a" * 40,
            "--output",
            str(output),
        ],
        cwd=ROOT,
        check=True,
    )
    report = json.loads(output.read_text())
    assert report["passed"] is True
    assert report["byte_identical"] is True
    assert report["checkout_wheel"]["sha256"] == report["sdist_rebuilt_wheel"]["sha256"]
    assert report["checkout_wheel"]["record_entries"] == report["checkout_wheel"]["members"]

    audit = tmp_path / "audit.json"
    subprocess.run(
        [
            sys.executable,
            "scripts/audit_v020_artifact_parity.py",
            "--sdist",
            str(dist / "agnxiv-0.2.0.tar.gz"),
            "--wheel",
            str(dist / "agnxiv-0.2.0-py3-none-any.whl"),
            "--result",
            str(output),
            "--output",
            str(audit),
        ],
        cwd=ROOT,
        check=True,
    )
    assert json.loads(audit.read_text())["passed"] is True


def test_sdist_rejects_path_traversal(tmp_path):
    sdist = tmp_path / "agnxiv-0.2.0.tar.gz"
    with tarfile.open(sdist, "w:gz") as archive:
        payload = b"escape"
        member = tarfile.TarInfo("agnxiv-0.2.0/../../escape")
        member.size = len(payload)
        archive.addfile(member, io.BytesIO(payload))
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--sdist",
            str(sdist),
            "--checkout-wheel",
            str(tmp_path / "missing.whl"),
            "--commit",
            "a" * 40,
            "--output",
            str(tmp_path / "report.json"),
        ],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
    )
    assert completed.returncode == 1
    assert "path traversal" in completed.stdout


def test_pinned_build_backend_is_exact():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires = ["hatchling==1.33.0"]' in pyproject
