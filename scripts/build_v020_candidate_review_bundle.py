#!/usr/bin/env python3
"""Build the deterministic five-file v0.2.0 independent-review bundle."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

EXPECTED = {
    "agnxiv-0.2.0-py3-none-any.whl",
    "agnxiv-0.2.0.tar.gz",
    "agnxiv-v0.2.0-artifact-parity.json",
    "agnxiv-v0.2.0-external-audit.json",
    "agnxiv-v0.2.0-release-manifest.json",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    by_name = {path.name: path for path in args.input}
    if set(by_name) != EXPECTED or len(args.input) != len(EXPECTED):
        raise SystemExit("input basenames must equal the frozen five-file contract")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(by_name):
            info = zipfile.ZipInfo(name)
            info.date_time = (1980, 1, 1, 0, 0, 0)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, by_name[name].read_bytes())
    report = {
        "schema": "agnxiv.release-candidate-review-bundle-build/1",
        "path": str(args.output),
        "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "file_count": len(EXPECTED),
        "files": sorted(EXPECTED),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
