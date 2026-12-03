#!/usr/bin/env python3
"""Resolve and build a deterministic closed agnXiv v0.2.0 wheelhouse."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from install_v020_offline_wheelhouse import (
    CORE_MEMBERS,
    EXPECTED_PROJECTS,
    SCHEMA,
    sha256_bytes,
    verify_archive,
    wheel_identity,
)

ZIP_TIME = (1980, 1, 1, 0, 0, 0)


def add_bytes(zf: zipfile.ZipFile, name: str, payload: bytes) -> None:
    info = zipfile.ZipInfo(name, ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    info.create_system = 3
    zf.writestr(info, payload)


def build(args: argparse.Namespace) -> dict[str, object]:
    for path in (args.wheel, args.constraints, args.installer):
        if not path.is_file():
            raise FileNotFoundError(path)
    with tempfile.TemporaryDirectory(prefix="agnxiv-wheelhouse-build-") as temporary:
        wheel_dir = Path(temporary) / "wheels"
        wheel_dir.mkdir()
        command = [
            args.resolver_python,
            "-m",
            "pip",
            "download",
            "--disable-pip-version-check",
            "--only-binary=:all:",
            "--dest",
            str(wheel_dir),
            "--constraint",
            str(args.constraints),
            f"{args.wheel.resolve()}[pdf]",
        ]
        subprocess.run(command, check=True)
        wheels = sorted(wheel_dir.glob("*.whl"), key=lambda path: path.name)
        identities: dict[str, str] = {}
        for wheel in wheels:
            project, version = wheel_identity(wheel.read_bytes())
            if project in identities:
                raise RuntimeError(f"duplicate wheel project: {project}")
            identities[project] = version
        if identities != EXPECTED_PROJECTS:
            raise RuntimeError(
                f"resolved closure mismatch: expected {EXPECTED_PROJECTS}, got {identities}"
            )
        payloads = {
            "constraints-cli.txt": args.constraints.read_bytes(),
            "install.py": args.installer.read_bytes(),
        }
        payloads.update({f"wheels/{wheel.name}": wheel.read_bytes() for wheel in wheels})
        files = [
            {"path": name, "size": len(payload), "sha256": sha256_bytes(payload)}
            for name, payload in sorted(payloads.items())
        ]
        manifest = {
            "schema": SCHEMA,
            "candidate_commit": args.commit,
            "version": "0.2.0",
            "published_release": False,
            "target": {
                "implementation": args.implementation,
                "python": args.python,
                "system": args.system,
                "machine": args.machine,
            },
            "projects": EXPECTED_PROJECTS,
            "files": files,
        }
        manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.output, "w") as zf:
            for name, payload in sorted(payloads.items()):
                add_bytes(zf, name, payload)
            add_bytes(zf, "WHEELHOUSE_MANIFEST.json", manifest_bytes)
        if set(zipfile.ZipFile(args.output).namelist()) != set(payloads) | {
            "WHEELHOUSE_MANIFEST.json"
        }:
            raise RuntimeError("unexpected final member set")
        verify_archive(args.output, expected_commit=args.commit, enforce_runtime=False)
        args.manifest.write_bytes(manifest_bytes)
        return {
            "archive": str(args.output),
            "archive_sha256": sha256_bytes(args.output.read_bytes()),
            "manifest": str(args.manifest),
            "projects": identities,
            "member_count": len(payloads) + 1,
            "core_members": sorted(CORE_MEMBERS),
            "pip_command": command,
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--constraints", type=Path, required=True)
    parser.add_argument("--installer", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--implementation", default="CPython")
    parser.add_argument("--python", required=True)
    parser.add_argument("--system", required=True)
    parser.add_argument("--machine", required=True)
    parser.add_argument("--resolver-python", default=sys.executable)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
