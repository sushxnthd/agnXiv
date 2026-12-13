#!/usr/bin/env python3
"""Verify and install the closed agnXiv v0.2.0 offline wheelhouse."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
import tempfile
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA = "agnxiv.offline-wheelhouse/1"
RESULT_SCHEMA = "agnxiv.offline-install/1"
EXPECTED_PROJECTS = {
    "agnxiv": "0.2.0",
    "annotated-doc": "0.0.5",
    "annotated-types": "0.8.0",
    "markdown-it-py": "4.2.0",
    "mdurl": "0.1.2",
    "pydantic": "2.14.1",
    "pydantic-core": "2.50.1",
    "pygments": "2.21.0",
    "pypdf": "6.21.4",
    "rich": "15.0.0",
    "shellingham": "1.5.4",
    "typer": "0.27.3",
    "typing-extensions": "4.16.0",
    "typing-inspection": "0.4.4",
}
CORE_MEMBERS = {
    "constraints-cli.txt",
    "install.py",
    "WHEELHOUSE_MANIFEST.json",
}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")


class WheelhouseError(ValueError):
    """The candidate artifact violates the frozen contract."""


def canonical_project(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        bool(name)
        and not name.startswith("/")
        and "\\" not in name
        and ":" not in name
        and path.parts
        and all(part not in {"", ".", ".."} for part in path.parts)
    )


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def wheel_identity(payload: bytes) -> tuple[str, str]:
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(payload)) as wheel:
            metadata_names = [
                name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")
            ]
            if len(metadata_names) != 1:
                raise WheelhouseError("wheel must contain exactly one METADATA file")
            message = BytesParser().parsebytes(wheel.read(metadata_names[0]))
    except (zipfile.BadZipFile, KeyError) as exc:
        raise WheelhouseError("invalid wheel archive") from exc
    name = message.get("Name")
    version = message.get("Version")
    if not name or not version:
        raise WheelhouseError("wheel METADATA lacks Name or Version")
    return canonical_project(name), version


def _load_archive(archive: Path) -> tuple[zipfile.ZipFile, dict[str, zipfile.ZipInfo]]:
    try:
        zf = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as exc:
        raise WheelhouseError("invalid wheelhouse ZIP") from exc
    infos = zf.infolist()
    names = [info.filename for info in infos]
    if len(names) != len(set(names)):
        zf.close()
        raise WheelhouseError("duplicate archive member")
    if any(not safe_member(name) for name in names):
        zf.close()
        raise WheelhouseError("unsafe archive member")
    if any(info.is_dir() for info in infos):
        zf.close()
        raise WheelhouseError("directories are not permitted")
    if any(stat.S_IFMT(info.external_attr >> 16) not in {0, stat.S_IFREG} for info in infos):
        zf.close()
        raise WheelhouseError("non-regular archive member")
    return zf, dict(zip(names, infos, strict=True))


def wheel_tag_compatible(member: str, target: dict[str, str]) -> bool:
    filename = PurePosixPath(member).name
    if not filename.endswith(".whl"):
        return False
    try:
        _, python_tag, abi_tag, platform_tag = filename[:-4].rsplit("-", 3)
    except ValueError:
        return False
    if "py3" in python_tag.split(".") and abi_tag == "none" and platform_tag == "any":
        return True
    minor = target["python"].replace(".", "")
    compatible_python = f"cp{minor}" in python_tag.split(".")
    compatible_abi = abi_tag == f"cp{minor}" or abi_tag.startswith("abi3")
    compatible_platform = (
        target["system"] == "Linux"
        and target["machine"] in platform_tag
        and ("linux" in platform_tag or "manylinux" in platform_tag)
    )
    return compatible_python and compatible_abi and compatible_platform


def verify_archive(
    archive: Path,
    *,
    expected_commit: str,
    enforce_runtime: bool = True,
) -> dict[str, Any]:
    if not HEX40.fullmatch(expected_commit):
        raise WheelhouseError("expected commit must be a lowercase 40-hex SHA")
    zf, infos = _load_archive(archive)
    try:
        if "WHEELHOUSE_MANIFEST.json" not in infos:
            raise WheelhouseError("missing manifest")
        try:
            manifest = json.loads(zf.read("WHEELHOUSE_MANIFEST.json"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise WheelhouseError("invalid manifest JSON") from exc
        if manifest.get("schema") != SCHEMA:
            raise WheelhouseError("unexpected manifest schema")
        if manifest.get("candidate_commit") != expected_commit:
            raise WheelhouseError("candidate commit mismatch")
        if manifest.get("version") != "0.2.0":
            raise WheelhouseError("candidate version mismatch")
        if manifest.get("published_release") is not False:
            raise WheelhouseError("artifact must remain unpublished")
        if manifest.get("projects") != EXPECTED_PROJECTS:
            raise WheelhouseError("manifest project closure mismatch")
        target = manifest.get("target")
        if not isinstance(target, dict):
            raise WheelhouseError("missing target binding")
        required_target = {"implementation", "python", "system", "machine"}
        if set(target) != required_target or not all(
            isinstance(target[key], str) and target[key] for key in required_target
        ):
            raise WheelhouseError("malformed target binding")
        if enforce_runtime:
            actual = {
                "implementation": platform.python_implementation(),
                "python": f"{sys.version_info.major}.{sys.version_info.minor}",
                "system": platform.system(),
                "machine": platform.machine(),
            }
            if target != actual:
                raise WheelhouseError(f"runtime target mismatch: expected {target}, got {actual}")
        files = manifest.get("files")
        if not isinstance(files, list) or not files:
            raise WheelhouseError("manifest files must be a non-empty list")
        entries: dict[str, dict[str, Any]] = {}
        for entry in files:
            if not isinstance(entry, dict) or set(entry) != {"path", "size", "sha256"}:
                raise WheelhouseError("malformed file entry")
            name = entry["path"]
            if not isinstance(name, str) or not safe_member(name):
                raise WheelhouseError("unsafe manifest path")
            if name in entries:
                raise WheelhouseError("duplicate manifest path")
            if not isinstance(entry["size"], int) or entry["size"] < 0:
                raise WheelhouseError("invalid file size")
            if not isinstance(entry["sha256"], str) or not HEX64.fullmatch(entry["sha256"]):
                raise WheelhouseError("invalid file digest")
            entries[name] = entry
        expected_members = set(entries) | {"WHEELHOUSE_MANIFEST.json"}
        if set(infos) != expected_members:
            raise WheelhouseError("archive member set does not match manifest")
        if not CORE_MEMBERS <= set(infos):
            raise WheelhouseError("missing frozen core member")
        if any(name.endswith((".tar.gz", ".zip")) for name in entries):
            raise WheelhouseError("source distributions are forbidden")
        wheel_projects: dict[str, str] = {}
        for name, entry in entries.items():
            payload = zf.read(name)
            if len(payload) != entry["size"] or sha256_bytes(payload) != entry["sha256"]:
                raise WheelhouseError(f"file binding mismatch: {name}")
            if name.startswith("wheels/"):
                if not name.endswith(".whl"):
                    raise WheelhouseError("wheel directory contains a non-wheel")
                if not wheel_tag_compatible(name, target):
                    raise WheelhouseError(f"incompatible wheel tag: {name}")
                project, version = wheel_identity(payload)
                if project in wheel_projects:
                    raise WheelhouseError(f"duplicate project wheel: {project}")
                wheel_projects[project] = version
        if wheel_projects != EXPECTED_PROJECTS:
            raise WheelhouseError(
                f"wheel project closure mismatch: expected {EXPECTED_PROJECTS}, got {wheel_projects}"
            )
        constraints = zf.read("constraints-cli.txt").decode("utf-8").splitlines()
        frozen = {}
        for line in constraints:
            if not line.strip():
                continue
            name, version = line.strip().split("==", 1)
            project = canonical_project(name)
            if project in frozen:
                raise WheelhouseError(f"duplicate constraint: {project}")
            frozen[project] = version
        if frozen != EXPECTED_PROJECTS:
            raise WheelhouseError("constraint closure mismatch")
        return manifest
    except (KeyError, UnicodeDecodeError, ValueError) as exc:
        if isinstance(exc, WheelhouseError):
            raise
        raise WheelhouseError("malformed wheelhouse") from exc
    finally:
        zf.close()


def _run(command: list[str], *, allowed_returncodes: set[int] | None = None) -> dict[str, Any]:
    process = subprocess.run(command, text=True, capture_output=True, check=False)
    record = {
        "command": command,
        "returncode": process.returncode,
        "stdout": process.stdout,
        "stderr": process.stderr,
    }
    allowed = {0} if allowed_returncodes is None else allowed_returncodes
    if process.returncode not in allowed:
        raise RuntimeError(json.dumps(record, sort_keys=True))
    return record


def install_archive(archive: Path, target_venv: Path, expected_commit: str) -> dict[str, Any]:
    manifest = verify_archive(archive, expected_commit=expected_commit)
    if target_venv.exists():
        raise WheelhouseError("target virtual environment already exists")
    with tempfile.TemporaryDirectory(prefix="agnxiv-wheelhouse-") as temporary:
        root = Path(temporary)
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                destination = root / info.filename
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(zf.read(info.filename))
        venv.EnvBuilder(with_pip=True, clear=False).create(target_venv)
        bin_dir = target_venv / ("Scripts" if os.name == "nt" else "bin")
        python = bin_dir / ("python.exe" if os.name == "nt" else "python")
        cli = bin_dir / ("agnxiv.exe" if os.name == "nt" else "agnxiv")
        commands = {
            "install": _run(
                [
                    str(python),
                    "-m",
                    "pip",
                    "install",
                    "--no-index",
                    "--find-links",
                    str(root / "wheels"),
                    "agnxiv[pdf]==0.2.0",
                ]
            ),
            "pip_check": _run([str(python), "-m", "pip", "check"]),
            "version": _run(
                [
                    str(python),
                    "-c",
                    "from importlib.metadata import version; print(version('agnxiv'))",
                ]
            ),
            "help": _run([str(cli), "--help"]),
            "doctor": _run([str(cli), "doctor"], allowed_returncodes={0, 2}),
        }
    if commands["version"]["stdout"].strip() != "0.2.0":
        raise WheelhouseError("installed version mismatch")
    try:
        doctor = json.loads(commands["doctor"]["stdout"])
    except json.JSONDecodeError as exc:
        raise WheelhouseError("doctor did not emit valid JSON") from exc
    if doctor.get("schema") != "agnxiv.readiness/1" or not isinstance(doctor.get("ready"), bool):
        raise WheelhouseError("doctor emitted an unexpected readiness record")
    return {
        "schema": RESULT_SCHEMA,
        "candidate_commit": expected_commit,
        "archive_sha256": sha256_bytes(archive.read_bytes()),
        "target": manifest["target"],
        "success": True,
        "network_index_disabled": True,
        "doctor_ready": doctor["ready"],
        "commands": commands,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("verify", "install"):
        sub = subparsers.add_parser(command)
        sub.add_argument("--archive", type=Path, required=True)
        sub.add_argument("--expected-commit", required=True)
    verify = subparsers.choices["verify"]
    verify.add_argument("--skip-runtime-check", action="store_true")
    install = subparsers.choices["install"]
    install.add_argument("--target-venv", type=Path, required=True)
    install.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "verify":
        result = verify_archive(
            args.archive,
            expected_commit=args.expected_commit,
            enforce_runtime=not args.skip_runtime_check,
        )
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    result = install_archive(args.archive, args.target_venv, args.expected_commit)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
