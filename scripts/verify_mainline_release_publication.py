#!/usr/bin/env python3
"""Fail-closed verification of re-downloaded mainline GitHub release assets."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

SHA256 = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
FIXED_ASSETS = {
    "agnxiv-service-sbom.json",
    "release-manifest.json",
    "SHA256SUMS",
}
REQUIRED_GATES = {
    "full_tests",
    "redbench",
    "locator_benchmark",
    "aggregation_benchmark",
    "trivy_high_critical",
    "reproducible_python_build",
}


class VerificationError(ValueError):
    """A downloaded release failed a publication invariant."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise VerificationError(reason)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_checksums(path: Path) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        require(raw and "  " in raw, f"malformed checksum row {line_number}")
        digest, relative = raw.split("  ", 1)
        require(SHA256.fullmatch(digest) is not None, f"invalid digest row {line_number}")
        require(relative == relative.strip(), f"whitespace in checksum path row {line_number}")
        candidate = Path(relative)
        require(not candidate.is_absolute(), f"absolute checksum path row {line_number}")
        require("\\" not in relative, f"backslash checksum path row {line_number}")
        require(".." not in candidate.parts, f"traversal checksum path row {line_number}")
        require(len(candidate.parts) == 2, f"unexpected checksum path row {line_number}")
        require(candidate.parts[0] in {"dist", "release"}, f"bad checksum root row {line_number}")
        name = candidate.name
        require(name not in rows, f"duplicate checksum asset {name}")
        rows[name] = digest
    return rows


def verify_release_assets(
    *,
    candidate_commit: str,
    version: str,
    tag: str,
    asset_metadata_path: Path,
    download_dir: Path,
) -> dict[str, object]:
    require(COMMIT.fullmatch(candidate_commit) is not None, "invalid candidate commit")
    require(tag == f"v{version}", "tag/version mismatch")

    metadata = json.loads(asset_metadata_path.read_text(encoding="utf-8"))
    require(isinstance(metadata, list), "asset metadata is not a list")
    metadata_names = [item.get("name") for item in metadata]
    require(len(metadata_names) == len(set(metadata_names)), "duplicate release asset name")
    require(all(item.get("state") == "uploaded" for item in metadata), "asset not uploaded")

    manifest_path = download_dir / "release-manifest.json"
    require(manifest_path.is_file(), "release manifest missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest.get("schema_version") == "agnxiv.release/1", "manifest schema mismatch")
    require(manifest.get("version") == version, "manifest version mismatch")
    require(manifest.get("tag") == tag, "manifest tag mismatch")
    require(manifest.get("git_commit") == candidate_commit, "manifest commit mismatch")
    python_artifacts = manifest.get("python_artifacts")
    require(isinstance(python_artifacts, list), "manifest artifact list missing")
    require(len(python_artifacts) == len(set(python_artifacts)), "duplicate Python artifact")
    require(len(python_artifacts) == 2, "expected wheel and sdist")
    require(any(name.endswith(".whl") for name in python_artifacts), "wheel missing")
    require(any(name.endswith(".tar.gz") for name in python_artifacts), "sdist missing")
    require(all(Path(name).name == name for name in python_artifacts), "unsafe artifact name")
    require(
        all(name.startswith(f"agnxiv-{version}") for name in python_artifacts),
        "distribution version mismatch",
    )
    require("@sha256:" in str(manifest.get("service_base_image", "")), "unpinned service image")
    require(
        SHA256.fullmatch(str(manifest.get("service_constraints_sha256", ""))) is not None,
        "invalid service constraints digest",
    )
    gates = manifest.get("release_gates")
    require(isinstance(gates, dict), "release gates missing")
    require(set(gates) == REQUIRED_GATES, "release gate set mismatch")
    require(all(value == "passed" for value in gates.values()), "release gate did not pass")

    expected_assets = set(python_artifacts) | FIXED_ASSETS
    require(set(metadata_names) == expected_assets, "release asset set mismatch")
    downloaded = {path.name for path in download_dir.iterdir() if path.is_file()}
    require(downloaded == expected_assets, "downloaded asset set mismatch")
    by_name = {item["name"]: item for item in metadata}
    for name in expected_assets:
        require(
            by_name[name].get("size") == (download_dir / name).stat().st_size,
            f"asset size mismatch: {name}",
        )

    checksums = parse_checksums(download_dir / "SHA256SUMS")
    expected_hashed = expected_assets - {"SHA256SUMS"}
    require(set(checksums) == expected_hashed, "checksum asset set mismatch")
    for name, digest in checksums.items():
        require(sha256(download_dir / name) == digest, f"checksum mismatch: {name}")

    return {
        "authorized": True,
        "candidate_commit": candidate_commit,
        "version": version,
        "tag": tag,
        "release_assets": sorted(expected_assets),
        "verified_payloads": sorted(expected_hashed),
        "wheel": next(name for name in python_artifacts if name.endswith(".whl")),
    }


def _fixture(root: Path, seed: int) -> tuple[Path, Path, str, str, str]:
    version, tag, commit = "0.2.0", "v0.2.0", f"{seed + 1:040x}"[-40:]
    asset_dir = root / "assets"
    asset_dir.mkdir()
    payloads = {
        "agnxiv-0.2.0-py3-none-any.whl": f"wheel-{seed}\n".encode(),
        "agnxiv-0.2.0.tar.gz": f"sdist-{seed}\n".encode(),
        "agnxiv-service-sbom.json": json.dumps({"seed": seed}).encode(),
    }
    for name, payload in payloads.items():
        (asset_dir / name).write_bytes(payload)
    manifest = {
        "schema_version": "agnxiv.release/1",
        "version": version,
        "tag": tag,
        "git_commit": commit,
        "python_artifacts": [
            "agnxiv-0.2.0-py3-none-any.whl",
            "agnxiv-0.2.0.tar.gz",
        ],
        "service_base_image": "python@sha256:" + "1" * 64,
        "service_constraints_sha256": "2" * 64,
        "release_gates": {key: "passed" for key in sorted(REQUIRED_GATES)},
    }
    (asset_dir / "release-manifest.json").write_text(
        json.dumps(manifest, sort_keys=True), encoding="utf-8"
    )
    hashed = [
        "agnxiv-0.2.0-py3-none-any.whl",
        "agnxiv-0.2.0.tar.gz",
        "agnxiv-service-sbom.json",
        "release-manifest.json",
    ]
    rows = []
    for name in hashed:
        prefix = "dist" if name.startswith("agnxiv-0.2.0") else "release"
        rows.append(f"{sha256(asset_dir / name)}  {prefix}/{name}")
    (asset_dir / "SHA256SUMS").write_text("\n".join(rows) + "\n", encoding="utf-8")
    metadata = [
        {"name": path.name, "state": "uploaded", "size": path.stat().st_size}
        for path in sorted(asset_dir.iterdir())
    ]
    metadata_path = root / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, sort_keys=True), encoding="utf-8")
    return metadata_path, asset_dir, version, tag, commit


def run_attack_matrix(output: Path | None = None) -> dict[str, object]:
    attacks = (
        "extra_asset", "missing_asset", "duplicate_asset", "incomplete_asset",
        "metadata_size", "manifest_schema", "manifest_version", "manifest_tag",
        "manifest_commit", "manifest_artifacts", "manifest_image", "manifest_constraints",
        "manifest_gate_set", "manifest_gate_value", "checksum_missing", "checksum_duplicate",
        "checksum_traversal", "checksum_absolute", "checksum_digest", "payload_mutation",
    )
    cases: list[dict[str, object]] = []
    for seed in range(8):
        with tempfile.TemporaryDirectory() as temp:
            metadata_path, asset_dir, version, tag, commit = _fixture(Path(temp), seed)
            verify_release_assets(candidate_commit=commit, version=version, tag=tag,
                                  asset_metadata_path=metadata_path, download_dir=asset_dir)
            cases.append({"seed": seed, "mutation": "valid", "accepted": True})
        for mutation in attacks:
            with tempfile.TemporaryDirectory() as temp:
                metadata_path, asset_dir, version, tag, commit = _fixture(Path(temp), seed)
                metadata = json.loads(metadata_path.read_text())
                manifest_path = asset_dir / "release-manifest.json"
                manifest = json.loads(manifest_path.read_text())
                checksum_path = asset_dir / "SHA256SUMS"
                rows = checksum_path.read_text().splitlines()
                if mutation == "extra_asset":
                    (asset_dir / "extra.bin").write_bytes(b"x")
                    metadata.append({"name": "extra.bin", "state": "uploaded", "size": 1})
                elif mutation == "missing_asset": (asset_dir / "agnxiv-service-sbom.json").unlink()
                elif mutation == "duplicate_asset": metadata.append(dict(metadata[0]))
                elif mutation == "incomplete_asset": metadata[0]["state"] = "new"
                elif mutation == "metadata_size": metadata[0]["size"] += 1
                elif mutation == "manifest_schema": manifest["schema_version"] = "agnxiv.release/0"
                elif mutation == "manifest_version": manifest["version"] = "0.2.1"
                elif mutation == "manifest_tag": manifest["tag"] = "v0.2.1"
                elif mutation == "manifest_commit": manifest["git_commit"] = "f" * 40
                elif mutation == "manifest_artifacts": manifest["python_artifacts"] = manifest["python_artifacts"][:1]
                elif mutation == "manifest_image": manifest["service_base_image"] = "python:3.11"
                elif mutation == "manifest_constraints": manifest["service_constraints_sha256"] = "bad"
                elif mutation == "manifest_gate_set": manifest["release_gates"].pop("redbench")
                elif mutation == "manifest_gate_value": manifest["release_gates"]["redbench"] = "failed"
                elif mutation == "checksum_missing": rows.pop()
                elif mutation == "checksum_duplicate": rows.append(rows[0])
                elif mutation == "checksum_traversal": rows[0] = rows[0].split("  ")[0] + "  dist/../wheel"
                elif mutation == "checksum_absolute": rows[0] = rows[0].split("  ")[0] + "  /tmp/wheel"
                elif mutation == "checksum_digest": rows[0] = "0" * 64 + "  " + rows[0].split("  ")[1]
                elif mutation == "payload_mutation":
                    target = asset_dir / "agnxiv-service-sbom.json"
                    target.write_bytes(target.read_bytes() + b"x")
                if mutation.startswith("manifest_"):
                    manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
                    for index, row in enumerate(rows):
                        if row.endswith("  release/release-manifest.json"):
                            rows[index] = (
                                f"{sha256(manifest_path)}  release/release-manifest.json"
                            )
                    checksum_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
                if mutation.startswith("checksum_"):
                    checksum_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
                for item in metadata:
                    candidate = asset_dir / str(item["name"])
                    if candidate.is_file():
                        item["size"] = candidate.stat().st_size
                if mutation == "metadata_size":
                    metadata[0]["size"] += 1
                metadata_path.write_text(json.dumps(metadata, sort_keys=True), encoding="utf-8")
                try:
                    verify_release_assets(candidate_commit=commit, version=version, tag=tag,
                                          asset_metadata_path=metadata_path, download_dir=asset_dir)
                    accepted = True
                except (VerificationError, FileNotFoundError, json.JSONDecodeError):
                    accepted = False
                cases.append({"seed": seed, "mutation": mutation, "accepted": accepted})
    attacks_seen = [case for case in cases if case["mutation"] != "valid"]
    controls = [case for case in cases if case["mutation"] == "valid"]
    payload = {
        "schema": "agnxiv.mainline-publication-stress/1",
        "cases": len(cases),
        "attack_cases": len(attacks_seen),
        "valid_controls": len(controls),
        "false_passes": sum(bool(case["accepted"]) for case in attacks_seen),
        "false_rejects": sum(not bool(case["accepted"]) for case in controls),
        "mutation_families": list(attacks),
    }
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("assets")
    verify.add_argument("--candidate", required=True)
    verify.add_argument("--version", required=True)
    verify.add_argument("--tag", required=True)
    verify.add_argument("--asset-metadata", type=Path, required=True)
    verify.add_argument("--download-dir", type=Path, required=True)
    stress = sub.add_parser("stress")
    stress.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "assets":
        result = verify_release_assets(candidate_commit=args.candidate, version=args.version,
                                       tag=args.tag, asset_metadata_path=args.asset_metadata,
                                       download_dir=args.download_dir)
    else:
        result = run_attack_matrix(args.output)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
