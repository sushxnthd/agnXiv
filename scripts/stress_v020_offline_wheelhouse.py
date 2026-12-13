#!/usr/bin/env python3
"""Run deterministic fail-closed mutations against the offline wheelhouse verifier."""

from __future__ import annotations

import argparse
import io
import json
import tempfile
import zipfile
from pathlib import Path

from install_v020_offline_wheelhouse import (
    EXPECTED_PROJECTS,
    SCHEMA,
    WheelhouseError,
    sha256_bytes,
    verify_archive,
)


def wheel_bytes(name: str, version: str) -> bytes:
    stream = io.BytesIO()
    dist = name.replace("-", "_")
    with zipfile.ZipFile(stream, "w") as wheel:
        wheel.writestr(
            f"{dist}-{version}.dist-info/METADATA",
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
        )
    return stream.getvalue()


def fixture() -> tuple[dict[str, bytes], dict]:
    payloads = {
        "constraints-cli.txt": (
            "\n".join(f"{name}=={version}" for name, version in EXPECTED_PROJECTS.items()) + "\n"
        ).encode(),
        "install.py": b"# independent synthetic fixture\n",
    }
    for name, version in EXPECTED_PROJECTS.items():
        payloads[f"wheels/{name}-{version}-py3-none-any.whl"] = wheel_bytes(name, version)
    manifest = {
        "schema": SCHEMA,
        "candidate_commit": "a" * 40,
        "version": "0.2.0",
        "published_release": False,
        "target": {
            "implementation": "CPython",
            "python": "3.11",
            "system": "Linux",
            "machine": "x86_64",
        },
        "projects": EXPECTED_PROJECTS,
        "files": [
            {"path": name, "size": len(data), "sha256": sha256_bytes(data)}
            for name, data in sorted(payloads.items())
        ],
    }
    return payloads, manifest


def write_archive(path: Path, payloads: dict[str, bytes], manifest: dict) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in payloads.items():
            archive.writestr(name, data)
        archive.writestr("WHEELHOUSE_MANIFEST.json", json.dumps(manifest))


def stress(output: Path) -> dict:
    false_passes = []
    family_counts = {
        "wrong_commit": 0,
        "bad_digest": 0,
        "missing_wheel": 0,
        "extra_sdist": 0,
        "constraint_drift": 0,
        "runtime_mismatch": 0,
    }
    families = list(family_counts)
    with tempfile.TemporaryDirectory(prefix="agnxiv-wheelhouse-stress-") as temporary:
        root = Path(temporary)
        for index in range(192):
            payloads, manifest = fixture()
            family = families[index % len(families)]
            family_counts[family] += 1
            enforce_runtime = False
            if family == "wrong_commit":
                manifest["candidate_commit"] = f"{index + 1:040x}"
            elif family == "bad_digest":
                entry = manifest["files"][index % len(manifest["files"])]
                entry["sha256"] = f"{index + 1:064x}"
            elif family == "missing_wheel":
                victim = sorted(name for name in payloads if name.startswith("wheels/"))[
                    index % len(EXPECTED_PROJECTS)
                ]
                payloads.pop(victim)
            elif family == "extra_sdist":
                payloads[f"wheels/injected-{index}.tar.gz"] = b"source"
            elif family == "constraint_drift":
                payloads["constraints-cli.txt"] += f"injected-{index}==1\n".encode()
            else:
                manifest["target"]["machine"] = f"wrong-{index}"
                enforce_runtime = True
            archive = root / f"attack-{index}.zip"
            write_archive(archive, payloads, manifest)
            try:
                verify_archive(
                    archive,
                    expected_commit="a" * 40,
                    enforce_runtime=enforce_runtime,
                )
            except WheelhouseError:
                continue
            false_passes.append({"index": index, "family": family})
    report = {
        "schema": "agnxiv.offline-wheelhouse-stress/1",
        "attack_cases": 192,
        "families": family_counts,
        "attack_false_passes": len(false_passes),
        "false_passes": false_passes,
        "passed": not false_passes,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = stress(args.output)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
