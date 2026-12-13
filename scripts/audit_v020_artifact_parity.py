#!/usr/bin/env python3
"""Independent rebuild audit for the frozen v0.2.0 artifact-parity claim."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdist", type=Path, default=Path("dist/agnxiv-0.2.0.tar.gz"))
    parser.add_argument(
        "--wheel", type=Path, default=Path("dist/agnxiv-0.2.0-py3-none-any.whl")
    )
    parser.add_argument(
        "--result", type=Path, default=Path("results/v020_artifact_parity/results.json")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("results/v020_artifact_parity/audit.json")
    )
    args = parser.parse_args()
    result_bytes = args.result.read_bytes()
    result = json.loads(result_bytes)
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "source"
        source.mkdir()
        safe = True
        with tarfile.open(args.sdist, "r:gz") as archive:
            for member in archive.getmembers():
                parts = PurePosixPath(member.name).parts
                safe &= bool(parts) and parts[0] == "agnxiv-0.2.0"
                safe &= ".." not in parts and not PurePosixPath(member.name).is_absolute()
                safe &= member.isdir() or member.isfile()
                if not safe:
                    break
                target = source.joinpath(*parts)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    payload = archive.extractfile(member)
                    if payload is None:
                        safe = False
                        break
                    with payload, target.open("wb") as output:
                        shutil.copyfileobj(payload, output)
        rebuilt = root / "rebuilt"
        rebuilt.mkdir()
        environment = os.environ.copy()
        environment["SOURCE_DATE_EPOCH"] = "0"
        if safe:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "build",
                    "--no-isolation",
                    "--wheel",
                    "--outdir",
                    str(rebuilt),
                    str(source / "agnxiv-0.2.0"),
                ],
                check=True,
                env=environment,
            )
        rebuilt_wheel = rebuilt / "agnxiv-0.2.0-py3-none-any.whl"
        with zipfile.ZipFile(args.wheel) as wheel:
            zip_integrity = wheel.testzip() is None
        passed = (
            safe
            and rebuilt_wheel.is_file()
            and args.wheel.read_bytes() == rebuilt_wheel.read_bytes()
            and zip_integrity
            and result["passed"] is True
            and result["byte_identical"] is True
            and result["sdist"]["sha256"] == digest(args.sdist)
            and result["checkout_wheel"]["sha256"] == digest(args.wheel)
            and result["sdist_rebuilt_wheel"]["sha256"] == digest(rebuilt_wheel)
        )
    report = {
        "schema": "agnxiv.artifact-parity-audit/1",
        "production_imports": 0,
        "independent_method": "independent safe extraction, rebuild, byte comparison, and ZIP CRC",
        "result_sha256": hashlib.sha256(result_bytes).hexdigest(),
        "safe_single_root": safe,
        "zip_crc_valid": zip_integrity,
        "byte_identical": passed,
        "passed": passed,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
