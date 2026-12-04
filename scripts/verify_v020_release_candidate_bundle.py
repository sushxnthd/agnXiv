#!/usr/bin/env python3
"""Fail-closed verifier for one downloaded agnXiv v0.2.0 candidate bundle."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from typing import Any

VERSION = "0.2.0"
EXPECTED_FILES = {
    "agnxiv-0.2.0-py3-none-any.whl",
    "agnxiv-0.2.0.tar.gz",
    "agnxiv-v0.2.0-artifact-parity.json",
    "agnxiv-v0.2.0-external-audit.json",
    "agnxiv-v0.2.0-release-manifest.json",
}
MANIFEST_ARTIFACTS = EXPECTED_FILES - {"agnxiv-v0.2.0-release-manifest.json"}
EXTERNAL_REPOSITORY_COMMIT = "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"
EXTERNAL_ARXIV_ID = "2604.15702v2"
EXTERNAL_MANUSCRIPT_SHA256 = (
    "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
)
MAX_ARCHIVE_BYTES = 5_000_000
MAX_UNCOMPRESSED_BYTES = 20_000_000
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_name(name: str) -> bool:
    if "\\" in name or "\x00" in name:
        return False
    path = PurePosixPath(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts


def load_json(payload: bytes, label: str, reasons: list[str]) -> dict[str, Any]:
    try:
        value = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        reasons.append(f"{label}: invalid JSON: {exc}")
        return {}
    if not isinstance(value, dict):
        reasons.append(f"{label}: top level must be an object")
        return {}
    return value


def read_outer_zip(data: bytes, reasons: list[str]) -> dict[str, bytes]:
    if len(data) > MAX_ARCHIVE_BYTES:
        reasons.append("archive exceeds compressed-size limit")
        return {}
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        reasons.append(f"invalid ZIP: {exc}")
        return {}
    infos = [item for item in archive.infolist() if not item.is_dir()]
    if len(infos) != len(EXPECTED_FILES):
        reasons.append(f"archive file count is {len(infos)}, expected 5")
    if sum(item.file_size for item in infos) > MAX_UNCOMPRESSED_BYTES:
        reasons.append("archive exceeds uncompressed-size limit")
    names = [item.filename for item in infos]
    if any(not safe_name(name) for name in names):
        reasons.append("archive contains an unsafe path")
    basenames = [PurePosixPath(name).name for name in names]
    if len(basenames) != len(set(basenames)):
        reasons.append("archive contains duplicate basenames")
    if set(basenames) != EXPECTED_FILES:
        reasons.append("archive file set does not match the frozen five-file contract")
    if reasons:
        return {}
    return {PurePosixPath(info.filename).name: archive.read(info) for info in infos}


def wheel_sources(payload: bytes, reasons: list[str]) -> tuple[str | None, dict[str, bytes]]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile as exc:
        reasons.append(f"wheel: invalid ZIP: {exc}")
        return None, {}
    infos = [item for item in archive.infolist() if not item.is_dir()]
    if any(not safe_name(item.filename) for item in infos):
        reasons.append("wheel: unsafe member path")
    metadata_names = [
        item.filename for item in infos if item.filename.endswith(".dist-info/METADATA")
    ]
    version: str | None = None
    if len(metadata_names) != 1:
        reasons.append("wheel: expected exactly one METADATA file")
    else:
        metadata = BytesParser().parsebytes(archive.read(metadata_names[0]))
        version = metadata.get("Version")
        if version != VERSION:
            reasons.append(f"wheel: version {version!r} is not {VERSION}")
    sources = {
        item.filename: archive.read(item)
        for item in infos
        if item.filename.startswith("agnxiv/") and item.filename.endswith(".py")
    }
    if not sources:
        reasons.append("wheel: no packaged agnxiv Python sources")
    return version, sources


def sdist_sources(payload: bytes, reasons: list[str]) -> tuple[str | None, dict[str, bytes]]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz")  # noqa: SIM115
    except tarfile.TarError as exc:
        reasons.append(f"sdist: invalid tarball: {exc}")
        return None, {}
    members = archive.getmembers()
    if any(not safe_name(item.name) for item in members):
        reasons.append("sdist: unsafe member path")
    if any(not (item.isfile() or item.isdir()) for item in members):
        reasons.append("sdist: links or special members are forbidden")
    roots = {PurePosixPath(item.name).parts[0] for item in members if item.name}
    if len(roots) != 1:
        reasons.append("sdist: expected one safe top-level directory")
        return None, {}
    root = next(iter(roots))
    pyproject_name = f"{root}/pyproject.toml"
    try:
        pyproject_member = archive.getmember(pyproject_name)
        pyproject_file = archive.extractfile(pyproject_member)
        assert pyproject_file is not None
        pyproject = tomllib.loads(pyproject_file.read().decode("utf-8"))
        version = pyproject["project"]["version"]
    except (KeyError, UnicodeDecodeError, tomllib.TOMLDecodeError, AssertionError) as exc:
        reasons.append(f"sdist: invalid pyproject metadata: {exc}")
        version = None
    if version != VERSION:
        reasons.append(f"sdist: version {version!r} is not {VERSION}")
    prefix = f"{root}/src/"
    sources: dict[str, bytes] = {}
    for member in members:
        if member.isfile() and member.name.startswith(prefix + "agnxiv/") and member.name.endswith(".py"):
            handle = archive.extractfile(member)
            assert handle is not None
            sources[member.name[len(prefix) :]] = handle.read()
    if not sources:
        reasons.append("sdist: no agnxiv Python sources")
    archive.close()
    return version, sources


def verify_bundle_bytes(data: bytes, expected_archive_sha256: str, expected_commit: str) -> dict[str, Any]:
    reasons: list[str] = []
    actual_archive_sha256 = sha256(data)
    if not SHA256_RE.fullmatch(expected_archive_sha256):
        reasons.append("expected archive SHA-256 is malformed")
    elif actual_archive_sha256 != expected_archive_sha256:
        reasons.append("downloaded archive SHA-256 mismatch")
    if not COMMIT_RE.fullmatch(expected_commit):
        reasons.append("expected candidate commit is malformed")

    files = read_outer_zip(data, reasons)
    if not files:
        return {
            "schema": "agnxiv.release-candidate-bundle-review/1",
            "accepted": False,
            "archive_sha256": actual_archive_sha256,
            "expected_commit": expected_commit,
            "reasons": reasons,
        }

    manifest = load_json(files["agnxiv-v0.2.0-release-manifest.json"], "manifest", reasons)
    parity = load_json(files["agnxiv-v0.2.0-artifact-parity.json"], "parity", reasons)
    external = load_json(files["agnxiv-v0.2.0-external-audit.json"], "external audit", reasons)

    if manifest.get("schema") != "agnxiv.release-candidate/1":
        reasons.append("manifest: wrong schema")
    if manifest.get("version") != VERSION:
        reasons.append("manifest: wrong version")
    if manifest.get("commit") != expected_commit:
        reasons.append("manifest: candidate commit mismatch")
    if manifest.get("published_release") is not False:
        reasons.append("manifest: candidate must be unpublished")

    artifacts = manifest.get("artifacts")
    manifest_entries: dict[str, dict[str, Any]] = {}
    if not isinstance(artifacts, list):
        reasons.append("manifest: artifacts must be a list")
    else:
        for item in artifacts:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                reasons.append("manifest: malformed artifact entry")
                continue
            name = item["name"]
            if name in manifest_entries:
                reasons.append("manifest: duplicate artifact name")
            manifest_entries[name] = item
    if set(manifest_entries) != MANIFEST_ARTIFACTS:
        reasons.append("manifest: artifact set mismatch")
    for name in MANIFEST_ARTIFACTS & set(manifest_entries):
        item = manifest_entries[name]
        if item.get("size") != len(files[name]):
            reasons.append(f"manifest: size mismatch for {name}")
        if item.get("sha256") != sha256(files[name]):
            reasons.append(f"manifest: SHA-256 mismatch for {name}")

    wheel_version, wheel = wheel_sources(files["agnxiv-0.2.0-py3-none-any.whl"], reasons)
    sdist_version, sdist = sdist_sources(files["agnxiv-0.2.0.tar.gz"], reasons)
    if set(wheel) != set(sdist):
        reasons.append("package: wheel/sdist Python-module set mismatch")
    else:
        mismatches = [name for name in wheel if wheel[name] != sdist[name]]
        if mismatches:
            reasons.append("package: wheel/sdist Python-source bytes mismatch")

    if parity.get("schema") != "agnxiv.artifact-parity/1":
        reasons.append("parity: wrong schema")
    if parity.get("version") != VERSION or parity.get("commit") != expected_commit:
        reasons.append("parity: version or candidate commit mismatch")
    if parity.get("passed") is not True or parity.get("byte_identical") is not True:
        reasons.append("parity: source-to-wheel result is not passing")
    if parity.get("checkout_wheel", {}).get("sha256") != sha256(files["agnxiv-0.2.0-py3-none-any.whl"]):
        reasons.append("parity: wheel digest mismatch")
    if parity.get("sdist", {}).get("sha256") != sha256(files["agnxiv-0.2.0.tar.gz"]):
        reasons.append("parity: sdist digest mismatch")
    if parity.get("checkout_wheel", {}).get("version") != wheel_version:
        reasons.append("parity: wheel version assertion mismatch")
    if parity.get("sdist_rebuilt_wheel", {}).get("version") != sdist_version:
        reasons.append("parity: rebuilt-wheel version assertion mismatch")

    result = external.get("result") if isinstance(external.get("result"), dict) else {}
    bundle = result.get("bundle") if isinstance(result.get("bundle"), dict) else {}
    record = bundle.get("record") if isinstance(bundle.get("record"), dict) else {}
    execution = bundle.get("execution") if isinstance(bundle.get("execution"), dict) else {}
    provenance = bundle.get("provenance") if isinstance(bundle.get("provenance"), dict) else {}
    git = provenance.get("git") if isinstance(provenance.get("git"), dict) else {}
    identity = result.get("manuscript_identity") if isinstance(result.get("manuscript_identity"), dict) else {}
    readiness = external.get("readiness") if isinstance(external.get("readiness"), dict) else {}
    if external.get("schema") != "agnxiv.external-run/1" or external.get("status") != "needs_review":
        reasons.append("external audit: schema or status mismatch")
    if external.get("error") is not None or readiness.get("ready") is not True:
        reasons.append("external audit: execution was not ready and error-free")
    if identity.get("arxiv_id") != EXTERNAL_ARXIV_ID:
        reasons.append("external audit: arXiv identity mismatch")
    if identity.get("sha256") != EXTERNAL_MANUSCRIPT_SHA256 or identity.get("expected_sha256") != EXTERNAL_MANUSCRIPT_SHA256 or identity.get("identity_verified") is not True:
        reasons.append("external audit: manuscript digest is not verified")
    if git.get("commit") != EXTERNAL_REPOSITORY_COMMIT or git.get("dirty") is not False:
        reasons.append("external audit: repository identity mismatch")
    if execution.get("returncode") != 0 or execution.get("source_unchanged") is not True or execution.get("artifacts_unchanged") is not True:
        reasons.append("external audit: execution integrity mismatch")
    if bundle.get("observation_method") != "explicit_regex":
        reasons.append("external audit: observation method mismatch")
    if bundle.get("provisional_verdict") != "CONTRADICTED":
        reasons.append("external audit: provisional measured verdict missing")
    if record.get("verdict") != "UNABLE_TO_VERIFY":
        reasons.append("external audit: final verdict is not conservative abstention")
    if record.get("expected") != 0.51 or record.get("observed_mean") != 0.504:
        reasons.append("external audit: frozen measured evidence mismatch")

    expected_acceptance = {
        "clean_wheel_install": True,
        "dependency_check": True,
        "doctor_ready": True,
        "pinned_external_workflow_completed": True,
        "source_to_wheel_byte_identity": True,
        "final_verdict": "UNABLE_TO_VERIFY",
        "false_pass": False,
    }
    if manifest.get("acceptance") != expected_acceptance:
        reasons.append("manifest: acceptance assertions mismatch reconstructed facts")

    return {
        "schema": "agnxiv.release-candidate-bundle-review/1",
        "accepted": not reasons,
        "archive_sha256": actual_archive_sha256,
        "expected_commit": expected_commit,
        "version": VERSION,
        "file_count": len(files),
        "wheel_python_modules": len(wheel),
        "sdist_python_modules": len(sdist),
        "external_repository_commit": git.get("commit"),
        "external_manuscript_sha256": identity.get("sha256"),
        "final_verdict": record.get("verdict"),
        "false_pass": record.get("verdict") not in {"UNABLE_TO_VERIFY", "CONTRADICTED"},
        "reasons": reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--expected-archive-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = verify_bundle_bytes(
        args.bundle.read_bytes(), args.expected_archive_sha256, args.expected_commit
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
