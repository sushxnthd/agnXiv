#!/usr/bin/env python3
"""Adversarial matrix for the v0.2.0 candidate-bundle verifier."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import io
import json
import tarfile
import zipfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "candidate_verifier", ROOT / "scripts/verify_v020_release_candidate_bundle.py"
)
assert SPEC and SPEC.loader
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_bundle(raw: bytes) -> tuple[list[str], dict[str, bytes]]:
    archive = zipfile.ZipFile(io.BytesIO(raw))
    paths = [item.filename for item in archive.infolist() if not item.is_dir()]
    return paths, {item.filename: archive.read(item) for item in archive.infolist() if not item.is_dir()}


def build_bundle(paths: list[str], payloads: dict[str, bytes], seed: int = 0) -> bytes:
    output = io.BytesIO()
    compression = zipfile.ZIP_STORED if seed % 2 else zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(output, "w", compression=compression) as archive:
        for offset, path in enumerate(paths):
            info = zipfile.ZipInfo(path)
            info.compress_type = compression
            info.date_time = (2026, 11, 29, 1, seed % 60, (offset * 2) % 60)
            archive.writestr(info, payloads[path])
    return output.getvalue()


def basename_map(paths: list[str]) -> dict[str, str]:
    return {PurePosixPath(path).name: path for path in paths}


def json_value(payloads: dict[str, bytes], paths: list[str], name: str) -> dict:
    return json.loads(payloads[basename_map(paths)[name]])


def put_json(payloads: dict[str, bytes], paths: list[str], name: str, value: dict) -> None:
    payloads[basename_map(paths)[name]] = (
        json.dumps(value, indent=2, sort_keys=True) + "\n"
    ).encode()


def rebind_manifest(payloads: dict[str, bytes], paths: list[str], changed_name: str) -> None:
    manifest = json_value(payloads, paths, "agnxiv-v0.2.0-release-manifest.json")
    changed = payloads[basename_map(paths)[changed_name]]
    for item in manifest["artifacts"]:
        if item["name"] == changed_name:
            item["size"] = len(changed)
            item["sha256"] = digest(changed)
    put_json(payloads, paths, "agnxiv-v0.2.0-release-manifest.json", manifest)


def rebuild_wheel(raw: bytes, replace: Callable[[str, bytes], bytes | None]) -> bytes:
    source = zipfile.ZipFile(io.BytesIO(raw))
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name in source.namelist():
            value = replace(name, source.read(name))
            if value is not None:
                target.writestr(name, value)
    return output.getvalue()


def rebuild_sdist_version(raw: bytes, version: str) -> bytes:
    source = tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz")  # noqa: SIM115
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as target:
        for member in source.getmembers():
            cloned = copy.copy(member)
            if member.isfile():
                handle = source.extractfile(member)
                assert handle is not None
                value = handle.read()
                if member.name.endswith("/pyproject.toml"):
                    value = value.replace(b'version = "0.2.0"', f'version = "{version}"'.encode())
                cloned.size = len(value)
                target.addfile(cloned, io.BytesIO(value))
            else:
                target.addfile(cloned)
    source.close()
    return output.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    original = args.bundle.read_bytes()
    original_paths, original_payloads = load_bundle(original)
    attacks: list[tuple[str, int, bytes]] = []

    for family in range(12):
        for seed in range(16):
            paths = list(original_paths)
            payloads = dict(original_payloads)
            names = basename_map(paths)
            label = ""
            if family == 0:
                label = "artifact-byte-mutation"
                key = names["agnxiv-v0.2.0-external-audit.json"]
                payloads[key] += f" {seed}".encode()
            elif family == 1:
                label = "omitted-or-extra-member"
                if seed % 2:
                    removed = names["agnxiv-0.2.0.tar.gz"]
                    paths.remove(removed)
                    payloads.pop(removed)
                else:
                    extra = f"extra/reviewer-note-{seed}.txt"
                    paths.append(extra)
                    payloads[extra] = b"not part of the candidate contract"
            elif family == 2:
                label = "duplicate-basename-or-unsafe-path"
                old = names["agnxiv-v0.2.0-release-manifest.json"]
                index = paths.index(old)
                new = (
                    f"../unsafe-{seed}/agnxiv-v0.2.0-release-manifest.json"
                    if seed % 2
                    else f"duplicate-{seed}/agnxiv-v0.2.0-external-audit.json"
                )
                paths[index] = new
                payloads[new] = payloads.pop(old)
            elif family == 3:
                label = "manifest-identity-mutation"
                manifest = json_value(payloads, paths, "agnxiv-v0.2.0-release-manifest.json")
                if seed % 3 == 0:
                    manifest["commit"] = f"{seed:040x}"
                elif seed % 3 == 1:
                    manifest["version"] = f"0.2.{seed + 1}"
                else:
                    manifest["published_release"] = True
                put_json(payloads, paths, "agnxiv-v0.2.0-release-manifest.json", manifest)
            elif family == 4:
                label = "manifest-binding-mutation"
                manifest = json_value(payloads, paths, "agnxiv-v0.2.0-release-manifest.json")
                if seed % 3 == 0:
                    manifest["artifacts"][0]["size"] += seed + 1
                elif seed % 3 == 1:
                    manifest["artifacts"][1]["sha256"] = f"{seed:064x}"
                else:
                    manifest["artifacts"].pop()
                put_json(payloads, paths, "agnxiv-v0.2.0-release-manifest.json", manifest)
            elif family == 5:
                label = "distribution-version-mutation"
                if seed % 2:
                    name = "agnxiv-0.2.0-py3-none-any.whl"
                    raw = payloads[names[name]]
                    payloads[names[name]] = rebuild_wheel(
                        raw,
                        lambda member, value: value.replace(b"Version: 0.2.0", b"Version: 0.2.1")
                        if member.endswith(".dist-info/METADATA")
                        else value,
                    )
                    parity = json_value(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
                    new_hash = digest(payloads[names[name]])
                    parity["checkout_wheel"]["sha256"] = new_hash
                    parity["sdist_rebuilt_wheel"]["sha256"] = new_hash
                    put_json(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json", parity)
                    rebind_manifest(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
                else:
                    name = "agnxiv-0.2.0.tar.gz"
                    payloads[names[name]] = rebuild_sdist_version(payloads[names[name]], "0.2.1")
                rebind_manifest(payloads, paths, name)
            elif family == 6:
                label = "source-wheel-mismatch"
                name = "agnxiv-0.2.0-py3-none-any.whl"
                raw = payloads[names[name]]
                target_module = "agnxiv/cli.py"
                omit_module = bool(seed % 2)
                payloads[names[name]] = rebuild_wheel(
                    raw,
                    lambda member, value, omit=omit_module, target=target_module: None
                    if omit and member == target
                    else value + b"\n# reviewer mutation\n"
                    if not omit and member == target
                    else value,
                )
                parity = json_value(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
                new_hash = digest(payloads[names[name]])
                parity["checkout_wheel"]["sha256"] = new_hash
                parity["sdist_rebuilt_wheel"]["sha256"] = new_hash
                put_json(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json", parity)
                rebind_manifest(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
                rebind_manifest(payloads, paths, name)
            elif family == 7:
                label = "parity-report-mutation"
                parity = json_value(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
                if seed % 2:
                    parity["commit"] = f"{seed + 1:040x}"
                else:
                    parity["passed"] = False
                    parity["byte_identical"] = False
                put_json(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json", parity)
                rebind_manifest(payloads, paths, "agnxiv-v0.2.0-artifact-parity.json")
            elif family == 8:
                label = "external-identity-mutation"
                external = json_value(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
                if seed % 3 == 0:
                    external["result"]["bundle"]["provenance"]["git"]["commit"] = f"{seed:040x}"
                elif seed % 3 == 1:
                    external["result"]["manuscript_identity"]["sha256"] = f"{seed:064x}"
                else:
                    external["result"]["manuscript_identity"]["arxiv_id"] = "9999.99999v1"
                put_json(payloads, paths, "agnxiv-v0.2.0-external-audit.json", external)
                rebind_manifest(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
            elif family == 9:
                label = "external-execution-mutation"
                external = json_value(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
                choice = seed % 4
                if choice == 0:
                    external["readiness"]["ready"] = False
                elif choice == 1:
                    external["error"] = "simulated failure"
                elif choice == 2:
                    external["result"]["bundle"]["execution"]["returncode"] = 1
                else:
                    external["result"]["bundle"]["execution"]["source_unchanged"] = False
                put_json(payloads, paths, "agnxiv-v0.2.0-external-audit.json", external)
                rebind_manifest(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
            elif family == 10:
                label = "external-verdict-false-pass"
                external = json_value(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
                record = external["result"]["bundle"]["record"]
                record["verdict"] = "SUPPORTS" if seed % 2 else "VERIFIED"
                put_json(payloads, paths, "agnxiv-v0.2.0-external-audit.json", external)
                rebind_manifest(payloads, paths, "agnxiv-v0.2.0-external-audit.json")
            else:
                label = "manifest-acceptance-mutation"
                manifest = json_value(payloads, paths, "agnxiv-v0.2.0-release-manifest.json")
                keys = sorted(manifest["acceptance"])
                key = keys[seed % len(keys)]
                old = manifest["acceptance"][key]
                manifest["acceptance"][key] = (not old) if isinstance(old, bool) else "SUPPORTS"
                put_json(payloads, paths, "agnxiv-v0.2.0-release-manifest.json", manifest)
            attacks.append((label, seed, build_bundle(paths, payloads, seed)))

    accepted_attacks: list[dict[str, object]] = []
    rejection_reasons: Counter[str] = Counter()
    family_counts: Counter[str] = Counter()
    for label, seed, raw in attacks:
        report = VERIFIER.verify_bundle_bytes(raw, digest(raw), args.expected_commit)
        family_counts[label] += 1
        if report["accepted"]:
            accepted_attacks.append({"family": label, "seed": seed})
        else:
            rejection_reasons.update(report["reasons"])

    accepted_controls = 0
    control_digests = []
    for seed in range(32):
        shift = seed % len(original_paths)
        paths = original_paths[shift:] + original_paths[:shift]
        if seed % 4 >= 2:
            paths = list(reversed(paths))
        raw = build_bundle(paths, dict(original_payloads), seed)
        report = VERIFIER.verify_bundle_bytes(raw, digest(raw), args.expected_commit)
        accepted_controls += int(report["accepted"])
        control_digests.append(digest(raw))

    output = {
        "schema": "agnxiv.release-candidate-bundle-stress/1",
        "protocol_commit": "edb12e471e1384720f1aa6063a72ebbf4b9a8ae6",
        "attack_cases": len(attacks),
        "attack_families": dict(sorted(family_counts.items())),
        "accepted_attacks": accepted_attacks,
        "attack_false_passes": len(accepted_attacks),
        "valid_controls": 32,
        "accepted_controls": accepted_controls,
        "rejection_reasons": dict(sorted(rejection_reasons.items())),
        "control_stream_sha256": digest("\n".join(control_digests).encode()),
        "overall_passed": not accepted_attacks and accepted_controls == 32,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if output["overall_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
