import importlib.util
import io
import json
import stat
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "a" * 40


def load_installer():
    spec = importlib.util.spec_from_file_location(
        "offline_installer",
        ROOT / "scripts/install_v020_offline_wheelhouse.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


INSTALLER = load_installer()


def wheel_bytes(name: str, version: str) -> bytes:
    stream = io.BytesIO()
    dist = name.replace("-", "_")
    with zipfile.ZipFile(stream, "w") as wheel:
        wheel.writestr(
            f"{dist}-{version}.dist-info/METADATA",
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
        )
    return stream.getvalue()


def valid_payloads() -> tuple[dict[str, bytes], dict]:
    payloads = {
        "constraints-cli.txt": (
            "\n".join(f"{name}=={version}" for name, version in INSTALLER.EXPECTED_PROJECTS.items())
            + "\n"
        ).encode(),
        "install.py": b"# frozen standalone installer\n",
    }
    for name, version in INSTALLER.EXPECTED_PROJECTS.items():
        payloads[f"wheels/{name}-{version}-py3-none-any.whl"] = wheel_bytes(name, version)
    manifest = {
        "schema": INSTALLER.SCHEMA,
        "candidate_commit": COMMIT,
        "version": "0.2.0",
        "published_release": False,
        "target": {
            "implementation": "CPython",
            "python": "3.11",
            "system": "Linux",
            "machine": "x86_64",
        },
        "projects": INSTALLER.EXPECTED_PROJECTS,
        "files": [
            {
                "path": name,
                "size": len(payload),
                "sha256": INSTALLER.sha256_bytes(payload),
            }
            for name, payload in sorted(payloads.items())
        ],
    }
    return payloads, manifest


def write_archive(path: Path, payloads: dict[str, bytes], manifest: dict) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in payloads.items():
            archive.writestr(name, payload)
        archive.writestr("WHEELHOUSE_MANIFEST.json", json.dumps(manifest))


def test_valid_closed_wheelhouse_passes_structural_verification(tmp_path):
    payloads, manifest = valid_payloads()
    archive = tmp_path / "valid.zip"
    write_archive(archive, payloads, manifest)
    observed = INSTALLER.verify_archive(archive, expected_commit=COMMIT, enforce_runtime=False)
    assert observed["candidate_commit"] == COMMIT
    assert observed["published_release"] is False


@pytest.mark.parametrize(
    "mutation,match",
    [
        ("wrong_commit", "candidate commit mismatch"),
        ("bad_digest", "file binding mismatch"),
        ("missing_project", "archive member set does not match manifest"),
        ("extra_sdist", "archive member set does not match manifest"),
        ("constraint_drift", "file binding mismatch"),
        ("runtime", "runtime target mismatch"),
    ],
)
def test_frozen_contract_fails_closed(tmp_path, mutation, match):
    payloads, manifest = valid_payloads()
    enforce_runtime = False
    if mutation == "wrong_commit":
        manifest["candidate_commit"] = "b" * 40
    elif mutation == "bad_digest":
        manifest["files"][0]["sha256"] = "0" * 64
    elif mutation == "missing_project":
        payloads.pop(next(name for name in payloads if name.startswith("wheels/")))
    elif mutation == "extra_sdist":
        payloads["wheels/injected-1.0.tar.gz"] = b"source"
    elif mutation == "constraint_drift":
        payloads["constraints-cli.txt"] += b"unexpected==1\n"
    elif mutation == "runtime":
        enforce_runtime = True
        manifest["target"]["python"] = "0.0"
    archive = tmp_path / f"{mutation}.zip"
    write_archive(archive, payloads, manifest)
    with pytest.raises(INSTALLER.WheelhouseError, match=match):
        INSTALLER.verify_archive(archive, expected_commit=COMMIT, enforce_runtime=enforce_runtime)


def test_path_traversal_and_duplicate_members_are_rejected(tmp_path):
    payloads, manifest = valid_payloads()
    traversal = tmp_path / "traversal.zip"
    write_archive(traversal, payloads, manifest)
    with zipfile.ZipFile(traversal, "a") as archive:
        archive.writestr("../escape", b"escape")
    with pytest.raises(INSTALLER.WheelhouseError, match="unsafe archive member"):
        INSTALLER.verify_archive(traversal, expected_commit=COMMIT, enforce_runtime=False)

    duplicate = tmp_path / "duplicate.zip"
    write_archive(duplicate, payloads, manifest)
    with zipfile.ZipFile(duplicate, "a") as archive:
        archive.writestr("constraints-cli.txt", b"replacement")
    with pytest.raises(INSTALLER.WheelhouseError, match="duplicate archive member"):
        INSTALLER.verify_archive(duplicate, expected_commit=COMMIT, enforce_runtime=False)


def test_symlink_member_and_incompatible_abi_are_rejected(tmp_path):
    payloads, manifest = valid_payloads()
    symlink = tmp_path / "symlink.zip"
    write_archive(symlink, payloads, manifest)
    with zipfile.ZipFile(symlink, "a") as archive:
        info = zipfile.ZipInfo("wheels/link.whl")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, b"target")
    with pytest.raises(INSTALLER.WheelhouseError, match="non-regular archive member"):
        INSTALLER.verify_archive(symlink, expected_commit=COMMIT, enforce_runtime=False)

    payloads, manifest = valid_payloads()
    old_name = next(name for name in payloads if "pydantic-core" in name)
    new_name = old_name.replace("py3-none-any", "cp310-cp310-manylinux_2_17_x86_64")
    payloads[new_name] = payloads.pop(old_name)
    entry = next(item for item in manifest["files"] if item["path"] == old_name)
    entry["path"] = new_name
    incompatible = tmp_path / "incompatible.zip"
    write_archive(incompatible, payloads, manifest)
    with pytest.raises(INSTALLER.WheelhouseError, match="incompatible wheel tag"):
        INSTALLER.verify_archive(incompatible, expected_commit=COMMIT, enforce_runtime=False)


def test_192_adversarial_mutations_have_zero_false_passes(tmp_path):
    false_passes = []
    for index in range(192):
        payloads, manifest = valid_payloads()
        family = index % 6
        if family == 0:
            manifest["candidate_commit"] = f"{index + 1:040x}"
        elif family == 1:
            entry = manifest["files"][index % len(manifest["files"])]
            entry["sha256"] = f"{index + 1:064x}"
        elif family == 2:
            victim = sorted(name for name in payloads if name.startswith("wheels/"))[
                index % len(INSTALLER.EXPECTED_PROJECTS)
            ]
            payloads.pop(victim)
        elif family == 3:
            payloads[f"wheels/injected-{index}.tar.gz"] = b"source"
        elif family == 4:
            payloads["constraints-cli.txt"] += f"injected-{index}==1\n".encode()
        else:
            manifest["target"]["machine"] = f"wrong-{index}"
        archive = tmp_path / f"attack-{index}.zip"
        write_archive(archive, payloads, manifest)
        try:
            INSTALLER.verify_archive(archive, expected_commit=COMMIT, enforce_runtime=family == 5)
        except INSTALLER.WheelhouseError:
            continue
        false_passes.append(index)
    assert false_passes == []


def test_workflow_disables_index_for_offline_install():
    workflow = (ROOT / ".github/workflows/release-candidate.yml").read_text()
    installer = (ROOT / "scripts/install_v020_offline_wheelhouse.py").read_text()
    assert "--no-index" in installer
    assert "--find-links" in installer
    assert "agnxiv-v0.2.0-offline-wheelhouse" in workflow
