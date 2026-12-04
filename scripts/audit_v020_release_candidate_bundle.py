#!/usr/bin/env python3
"""Independent, zero-production-import audit of the v0.2.0 bundle."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

FILES = {
    "agnxiv-0.2.0-py3-none-any.whl",
    "agnxiv-0.2.0.tar.gz",
    "agnxiv-v0.2.0-artifact-parity.json",
    "agnxiv-v0.2.0-external-audit.json",
    "agnxiv-v0.2.0-release-manifest.json",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--expected-archive-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.bundle.read_bytes()
    failures: list[str] = []
    if digest(raw) != args.expected_archive_sha256:
        failures.append("outer digest")

    outer = zipfile.ZipFile(io.BytesIO(raw))
    infos = [item for item in outer.infolist() if not item.is_dir()]
    names = [PurePosixPath(item.filename).name for item in infos]
    if len(infos) != 5 or len(set(names)) != 5 or set(names) != FILES:
        failures.append("closed file set")
    if any(PurePosixPath(item.filename).is_absolute() or ".." in PurePosixPath(item.filename).parts for item in infos):
        failures.append("safe paths")
    payloads = {PurePosixPath(item.filename).name: outer.read(item) for item in infos}

    manifest = json.loads(payloads["agnxiv-v0.2.0-release-manifest.json"])
    parity = json.loads(payloads["agnxiv-v0.2.0-artifact-parity.json"])
    external = json.loads(payloads["agnxiv-v0.2.0-external-audit.json"])
    if (
        manifest.get("schema") != "agnxiv.release-candidate/1"
        or manifest.get("version") != "0.2.0"
        or manifest.get("commit") != args.expected_commit
        or manifest.get("published_release") is not False
    ):
        failures.append("manifest identity")
    entries = {item["name"]: item for item in manifest.get("artifacts", [])}
    expected_entries = FILES - {"agnxiv-v0.2.0-release-manifest.json"}
    if set(entries) != expected_entries:
        failures.append("manifest file set")
    for name in expected_entries & set(entries):
        if entries[name].get("size") != len(payloads[name]) or entries[name].get("sha256") != digest(payloads[name]):
            failures.append(f"manifest binding:{name}")

    wheel = zipfile.ZipFile(io.BytesIO(payloads["agnxiv-0.2.0-py3-none-any.whl"]))
    metadata_names = [name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")]
    wheel_version = None
    if len(metadata_names) == 1:
        wheel_version = BytesParser().parsebytes(wheel.read(metadata_names[0])).get("Version")
    wheel_sources = {
        name: wheel.read(name)
        for name in wheel.namelist()
        if name.startswith("agnxiv/") and name.endswith(".py")
    }

    sdist = tarfile.open(  # noqa: SIM115
        fileobj=io.BytesIO(payloads["agnxiv-0.2.0.tar.gz"]), mode="r:gz"
    )
    roots = {PurePosixPath(item.name).parts[0] for item in sdist.getmembers() if item.name}
    if len(roots) != 1 or any(not (item.isfile() or item.isdir()) for item in sdist.getmembers()):
        failures.append("sdist shape")
        root = ""
    else:
        root = next(iter(roots))
    pyproject_handle = sdist.extractfile(f"{root}/pyproject.toml")
    assert pyproject_handle is not None
    sdist_version = tomllib.loads(pyproject_handle.read().decode())["project"]["version"]
    prefix = f"{root}/src/"
    sdist_sources = {}
    for item in sdist.getmembers():
        if item.isfile() and item.name.startswith(prefix + "agnxiv/") and item.name.endswith(".py"):
            handle = sdist.extractfile(item)
            assert handle is not None
            sdist_sources[item.name[len(prefix) :]] = handle.read()
    if wheel_version != "0.2.0" or sdist_version != "0.2.0":
        failures.append("distribution version")
    if wheel_sources != sdist_sources:
        failures.append("source/wheel parity")
    sdist.close()

    if (
        parity.get("schema") != "agnxiv.artifact-parity/1"
        or parity.get("commit") != args.expected_commit
        or parity.get("passed") is not True
        or parity.get("byte_identical") is not True
        or parity.get("checkout_wheel", {}).get("sha256") != digest(payloads["agnxiv-0.2.0-py3-none-any.whl"])
        or parity.get("sdist", {}).get("sha256") != digest(payloads["agnxiv-0.2.0.tar.gz"])
    ):
        failures.append("parity report")

    result = external["result"]
    bundle = result["bundle"]
    record = bundle["record"]
    identity = result["manuscript_identity"]
    execution = bundle["execution"]
    if (
        external.get("schema") != "agnxiv.external-run/1"
        or external.get("status") != "needs_review"
        or external.get("error") is not None
        or external.get("readiness", {}).get("ready") is not True
        or identity.get("arxiv_id") != "2604.15702v2"
        or identity.get("sha256") != "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
        or identity.get("identity_verified") is not True
        or bundle.get("provenance", {}).get("git", {}).get("commit") != "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"
        or bundle.get("provenance", {}).get("git", {}).get("dirty") is not False
        or execution.get("returncode") != 0
        or execution.get("source_unchanged") is not True
        or execution.get("artifacts_unchanged") is not True
        or bundle.get("observation_method") != "explicit_regex"
        or bundle.get("provisional_verdict") != "CONTRADICTED"
        or record.get("verdict") != "UNABLE_TO_VERIFY"
        or record.get("expected") != 0.51
        or record.get("observed_mean") != 0.504
    ):
        failures.append("external audit semantics")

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
        failures.append("acceptance reconstruction")

    report = {
        "schema": "agnxiv.release-candidate-bundle-independent-audit/1",
        "passed": not failures,
        "archive_sha256": digest(raw),
        "candidate_commit": args.expected_commit,
        "file_count": len(infos),
        "wheel_python_modules": len(wheel_sources),
        "sdist_python_modules": len(sdist_sources),
        "final_verdict": record.get("verdict"),
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
