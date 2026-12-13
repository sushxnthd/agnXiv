#!/usr/bin/env python3
"""Independent in-memory audit of the mainline draft-first asset boundary."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

FIXED = {"agnxiv-service-sbom.json", "release-manifest.json", "SHA256SUMS"}
GATES = {
    "full_tests", "redbench", "locator_benchmark", "aggregation_benchmark",
    "trivy_high_critical", "reproducible_python_build",
}
ATTACKS = (
    "extra_asset", "missing_asset", "duplicate_asset", "incomplete_asset",
    "metadata_size", "manifest_schema", "manifest_version", "manifest_tag",
    "manifest_commit", "manifest_artifacts", "manifest_image", "manifest_constraints",
    "manifest_gate_set", "manifest_gate_value", "checksum_missing", "checksum_duplicate",
    "checksum_traversal", "checksum_absolute", "checksum_digest", "payload_mutation",
)


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def fixture(seed: int) -> dict[str, object]:
    version, tag, commit = "0.2.0", "v0.2.0", f"{seed + 1:040x}"[-40:]
    distributions = ["agnxiv-0.2.0-py3-none-any.whl", "agnxiv-0.2.0.tar.gz"]
    manifest = {
        "schema_version": "agnxiv.release/1", "version": version, "tag": tag,
        "git_commit": commit, "python_artifacts": distributions,
        "service_base_image": "python@sha256:" + "1" * 64,
        "service_constraints_sha256": "2" * 64,
        "release_gates": {gate: "passed" for gate in sorted(GATES)},
    }
    assets = {
        distributions[0]: f"wheel-{seed}\n".encode(),
        distributions[1]: f"sdist-{seed}\n".encode(),
        "agnxiv-service-sbom.json": json.dumps({"seed": seed}).encode(),
        "release-manifest.json": json.dumps(manifest, sort_keys=True).encode(),
    }
    checksum_rows = [
        (digest(payload), f"{'dist' if name in distributions else 'release'}/{name}")
        for name, payload in assets.items()
    ]
    assets["SHA256SUMS"] = (
        "\n".join(f"{item_digest}  {path}" for item_digest, path in checksum_rows) + "\n"
    ).encode()
    metadata = [
        {"name": name, "state": "uploaded", "size": len(payload)}
        for name, payload in sorted(assets.items())
    ]
    return {"version": version, "tag": tag, "commit": commit, "manifest": manifest,
            "assets": assets, "checksum_rows": checksum_rows, "metadata": metadata}


def accepted(case: dict[str, object]) -> bool:
    try:
        version, tag, commit = case["version"], case["tag"], case["commit"]
        manifest = case["manifest"]
        assets = case["assets"]
        metadata = case["metadata"]
        rows = case["checksum_rows"]
        if not isinstance(version, str) or tag != f"v{version}": return False
        if not isinstance(commit, str) or len(commit) != 40: return False
        names = [item.get("name") for item in metadata]
        if len(names) != len(set(names)): return False
        if any(item.get("state") != "uploaded" for item in metadata): return False
        if manifest.get("schema_version") != "agnxiv.release/1": return False
        if (manifest.get("version"), manifest.get("tag"), manifest.get("git_commit")) != (version, tag, commit): return False
        distributions = manifest.get("python_artifacts")
        if not isinstance(distributions, list) or len(distributions) != 2: return False
        if len(distributions) != len(set(distributions)): return False
        if sum(str(name).endswith(".whl") for name in distributions) != 1: return False
        if sum(str(name).endswith(".tar.gz") for name in distributions) != 1: return False
        if any(PurePosixPath(str(name)).name != name for name in distributions): return False
        if any(not str(name).startswith(f"agnxiv-{version}") for name in distributions): return False
        if "@sha256:" not in str(manifest.get("service_base_image", "")): return False
        constraints = str(manifest.get("service_constraints_sha256", ""))
        if len(constraints) != 64 or any(ch not in "0123456789abcdef" for ch in constraints): return False
        gates = manifest.get("release_gates")
        if not isinstance(gates, dict) or set(gates) != GATES: return False
        if set(gates.values()) != {"passed"}: return False
        expected = set(distributions) | FIXED
        if set(names) != expected or set(assets) != expected: return False
        by_name = {item["name"]: item for item in metadata}
        if any(by_name[name]["size"] != len(assets[name]) for name in expected): return False
        checksum_names: set[str] = set()
        for item_digest, raw_path in rows:
            path = PurePosixPath(raw_path)
            if len(item_digest) != 64 or any(ch not in "0123456789abcdef" for ch in item_digest): return False
            if path.is_absolute() or ".." in path.parts or len(path.parts) != 2: return False
            if path.parts[0] not in {"dist", "release"}: return False
            if path.name in checksum_names: return False
            checksum_names.add(path.name)
            if path.name not in assets or digest(assets[path.name]) != item_digest: return False
        if checksum_names != expected - {"SHA256SUMS"}: return False
        manifest_bytes = json.dumps(manifest, sort_keys=True).encode()
        if assets["release-manifest.json"] != manifest_bytes: return False
        expected_checksum_bytes = (
            "\n".join(f"{item_digest}  {path}" for item_digest, path in rows) + "\n"
        ).encode()
        return assets["SHA256SUMS"] == expected_checksum_bytes
    except (KeyError, TypeError, ValueError):
        return False


def mutate(case: dict[str, object], name: str) -> None:
    assets, metadata, manifest, rows = case["assets"], case["metadata"], case["manifest"], case["checksum_rows"]
    if name == "extra_asset": assets["extra.bin"] = b"x"; metadata.append({"name": "extra.bin", "state": "uploaded", "size": 1})
    elif name == "missing_asset": assets.pop("agnxiv-service-sbom.json")
    elif name == "duplicate_asset": metadata.append(dict(metadata[0]))
    elif name == "incomplete_asset": metadata[0]["state"] = "new"
    elif name == "metadata_size": metadata[0]["size"] += 1
    elif name == "manifest_schema": manifest["schema_version"] = "agnxiv.release/0"
    elif name == "manifest_version": manifest["version"] = "0.2.1"
    elif name == "manifest_tag": manifest["tag"] = "v0.2.1"
    elif name == "manifest_commit": manifest["git_commit"] = "f" * 40
    elif name == "manifest_artifacts": manifest["python_artifacts"] = manifest["python_artifacts"][:1]
    elif name == "manifest_image": manifest["service_base_image"] = "python:3.11"
    elif name == "manifest_constraints": manifest["service_constraints_sha256"] = "bad"
    elif name == "manifest_gate_set": manifest["release_gates"].pop("redbench")
    elif name == "manifest_gate_value": manifest["release_gates"]["redbench"] = "failed"
    elif name == "checksum_missing": rows.pop()
    elif name == "checksum_duplicate": rows.append(rows[0])
    elif name == "checksum_traversal": rows[0] = (rows[0][0], "dist/../wheel")
    elif name == "checksum_absolute": rows[0] = (rows[0][0], "/tmp/wheel")
    elif name == "checksum_digest": rows[0] = ("0" * 64, rows[0][1])
    elif name == "payload_mutation": assets["agnxiv-service-sbom.json"] += b"x"
    if name.startswith("manifest_"):
        assets["release-manifest.json"] = json.dumps(manifest, sort_keys=True).encode()
        for index, (_, path) in enumerate(rows):
            if path == "release/release-manifest.json": rows[index] = (digest(assets["release-manifest.json"]), path)
    if name.startswith(("manifest_", "checksum_")):
        assets["SHA256SUMS"] = ("\n".join(f"{d}  {p}" for d, p in rows) + "\n").encode()
    for item in metadata:
        if item["name"] in assets: item["size"] = len(assets[item["name"]])
    if name == "metadata_size": metadata[0]["size"] += 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    controls = attacks = false_passes = false_rejects = 0
    for seed in range(8):
        control = fixture(seed); controls += 1; false_rejects += not accepted(control)
        for attack in ATTACKS:
            case = fixture(seed); mutate(case, attack); attacks += 1; false_passes += accepted(case)
    payload = {"schema": "agnxiv.mainline-publication-audit/1", "method": "zero-production-import in-memory verifier",
               "attack_cases": attacks, "valid_controls": controls, "false_passes": false_passes,
               "false_rejects": false_rejects, "mutation_families": list(ATTACKS)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, sort_keys=True))
    return 0 if false_passes == false_rejects == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
