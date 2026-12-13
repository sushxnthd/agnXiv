#!/usr/bin/env python3
"""Safely rebuild the v0.2.0 wheel from its sdist and require byte identity."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_ROOT = "agnxiv-0.2.0"
EXPECTED_WHEEL = "agnxiv-0.2.0-py3-none-any.whl"
EXPECTED_SDIST = "agnxiv-0.2.0.tar.gz"
EXPECTED_BACKEND = "1.33.0"
EXPECTED_ENTRY_POINT = "agnxiv = agnxiv.cli:app"


class ParityError(ValueError):
    """An artifact parity invariant failed."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ParityError(reason)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def safe_extract_sdist(sdist: Path, destination: Path) -> tuple[Path, int]:
    require(sdist.name == EXPECTED_SDIST, "unexpected sdist filename")
    destination.mkdir(parents=True, exist_ok=True)
    members_seen = 0
    with tarfile.open(sdist, "r:gz") as archive:
        members = archive.getmembers()
        require(bool(members), "sdist is empty")
        for member in members:
            path = PurePosixPath(member.name)
            require(not path.is_absolute(), "sdist contains an absolute path")
            require(".." not in path.parts, "sdist contains path traversal")
            require(path.parts and path.parts[0] == EXPECTED_ROOT, "sdist root mismatch")
            require(member.isdir() or member.isfile(), "sdist contains a non-regular member")
            target = destination.joinpath(*path.parts)
            resolved = target.resolve()
            require(
                resolved == destination.resolve()
                or destination.resolve() in resolved.parents,
                "sdist member escapes extraction root",
            )
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                require(source is not None, "regular sdist member has no payload")
                with source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
            members_seen += 1
    root = destination / EXPECTED_ROOT
    require(root.is_dir(), "sdist root directory is missing")
    return root, members_seen


def record_digest(data: bytes) -> str:
    encoded = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=")
    return "sha256=" + encoded.decode("ascii")


def inspect_wheel(path: Path) -> dict:
    require(path.name == EXPECTED_WHEEL, "unexpected wheel filename")
    with zipfile.ZipFile(path) as wheel:
        names = wheel.namelist()
        require(len(names) == len(set(names)), "wheel contains duplicate members")
        require("agnxiv/cli.py" in names, "wheel is missing agnxiv/cli.py")
        metadata_name = "agnxiv-0.2.0.dist-info/METADATA"
        entry_points_name = "agnxiv-0.2.0.dist-info/entry_points.txt"
        record_name = "agnxiv-0.2.0.dist-info/RECORD"
        for required in (metadata_name, entry_points_name, record_name):
            require(required in names, f"wheel is missing {required}")
        metadata = wheel.read(metadata_name).decode("utf-8")
        require("Version: 0.2.0\n" in metadata, "wheel version metadata mismatch")
        entry_points = wheel.read(entry_points_name).decode("utf-8")
        require(EXPECTED_ENTRY_POINT in entry_points, "wheel console entry point mismatch")

        rows = list(csv.reader(wheel.read(record_name).decode("utf-8").splitlines()))
        require(len(rows) == len(names), "wheel RECORD member count mismatch")
        by_name = {row[0]: row for row in rows}
        require(set(by_name) == set(names), "wheel RECORD coverage mismatch")
        for name in names:
            row = by_name[name]
            require(len(row) == 3, f"malformed RECORD row for {name}")
            if name == record_name:
                require(row[1:] == ["", ""], "RECORD self-row must be unhashed")
                continue
            payload = wheel.read(name)
            require(row[1] == record_digest(payload), f"RECORD digest mismatch for {name}")
            require(row[2] == str(len(payload)), f"RECORD size mismatch for {name}")
    return {
        "sha256": sha256(path),
        "members": len(names),
        "record_entries": len(rows),
        "version": "0.2.0",
        "console_entry_point": EXPECTED_ENTRY_POINT,
        "cli_module": "agnxiv/cli.py",
    }


def rebuild_and_verify(
    *, sdist: Path, checkout_wheel: Path, commit: str, output: Path, workdir: Path | None
) -> dict:
    require(len(commit) == 40 and all(char in "0123456789abcdef" for char in commit), "invalid commit")
    owned_temp = tempfile.TemporaryDirectory() if workdir is None else None
    root = Path(owned_temp.name) if owned_temp is not None else workdir
    assert root is not None
    try:
        extracted, sdist_members = safe_extract_sdist(sdist, root / "source")
        try:
            backend = importlib.metadata.version("hatchling")
        except importlib.metadata.PackageNotFoundError as error:
            raise ParityError("hatchling build backend is not installed") from error
        require(backend == EXPECTED_BACKEND, "unpinned hatchling backend")
        rebuilt_dir = root / "rebuilt"
        rebuilt_dir.mkdir(parents=True, exist_ok=True)
        environment = os.environ.copy()
        environment.setdefault("SOURCE_DATE_EPOCH", "0")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "build",
                "--no-isolation",
                "--wheel",
                "--outdir",
                str(rebuilt_dir),
                str(extracted),
            ],
            check=True,
            env=environment,
        )
        rebuilt_wheel = rebuilt_dir / EXPECTED_WHEEL
        require(rebuilt_wheel.is_file(), "sdist rebuild did not produce the expected wheel")
        checkout = inspect_wheel(checkout_wheel)
        rebuilt = inspect_wheel(rebuilt_wheel)
        require(checkout_wheel.read_bytes() == rebuilt_wheel.read_bytes(), "rebuilt wheel is not byte-identical")
        report = {
            "schema": "agnxiv.artifact-parity/1",
            "commit": commit,
            "version": "0.2.0",
            "build_backend": f"hatchling=={backend}",
            "source_date_epoch": environment["SOURCE_DATE_EPOCH"],
            "sdist": {
                "name": sdist.name,
                "sha256": sha256(sdist),
                "members": sdist_members,
                "safe_single_root": True,
            },
            "checkout_wheel": checkout,
            "sdist_rebuilt_wheel": rebuilt,
            "byte_identical": True,
            "passed": True,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return report
    finally:
        if owned_temp is not None:
            owned_temp.cleanup()


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser()
    root.add_argument("--sdist", type=Path, required=True)
    root.add_argument("--checkout-wheel", type=Path, required=True)
    root.add_argument("--commit", required=True)
    root.add_argument("--output", type=Path, required=True)
    root.add_argument("--workdir", type=Path)
    return root


def main() -> None:
    args = parser().parse_args()
    try:
        report = rebuild_and_verify(
            sdist=args.sdist,
            checkout_wheel=args.checkout_wheel,
            commit=args.commit,
            output=args.output,
            workdir=args.workdir,
        )
    except ParityError as error:
        print(json.dumps({"passed": False, "reason": str(error)}, sort_keys=True))
        raise SystemExit(1) from error
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
