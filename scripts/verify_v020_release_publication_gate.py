#!/usr/bin/env python3
"""Fail-closed authorization and asset gate for the v0.2.0 GitHub release."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import tempfile
from pathlib import Path

EXPECTED_RELEASE_ASSETS = {
    "agnxiv-0.2.0-py3-none-any.whl",
    "agnxiv-0.2.0.tar.gz",
    "agnxiv-v0.2.0-artifact-parity.json",
    "agnxiv-v0.2.0-external-audit.json",
    "agnxiv-v0.2.0-release-manifest.json",
}
EXPECTED_MANIFEST_ARTIFACTS = EXPECTED_RELEASE_ASSETS - {
    "agnxiv-v0.2.0-release-manifest.json"
}
CONFIRMATION = "PUBLISH v0.2.0"
EXTERNAL_REPOSITORY_COMMIT = "2f83d0fa506e7af2b72ca191b65ce42e07c9e185"
EXTERNAL_ARXIV_ID = "2604.15702v2"
EXTERNAL_MANUSCRIPT_SHA256 = (
    "f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7"
)


class GateError(ValueError):
    """A release state failed a publication invariant."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise GateError(reason)


def authorize_preflight(
    *,
    confirmation: str,
    candidate_commit: str,
    branch_head: str,
    release_state: str,
    target_commit: str | None,
) -> dict:
    require(confirmation == CONFIRMATION, "confirmation phrase mismatch")
    require(
        re.fullmatch(r"[0-9a-f]{40}", candidate_commit) is not None,
        "candidate is not a lowercase 40-character commit",
    )
    require(candidate_commit == branch_head, "candidate is not the current branch head")
    require(
        release_state in {"absent", "draft", "tag_only"},
        "release is already public or has an unknown state",
    )
    if release_state == "absent":
        require(target_commit is None, "absent release unexpectedly has a target")
    else:
        require(target_commit == candidate_commit, "existing tag targets another commit")
    return {
        "authorized": True,
        "candidate_commit": candidate_commit,
        "release_state": release_state,
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_object(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise GateError(f"{label} is not valid JSON: {error}") from error
    require(isinstance(value, dict), f"{label} is not an object")
    return value


def authorize_external_audit(external: dict) -> dict:
    result = external.get("result")
    require(isinstance(result, dict), "external audit result is missing")
    bundle = result.get("bundle")
    require(isinstance(bundle, dict), "external audit bundle is missing")
    record = bundle.get("record")
    require(isinstance(record, dict), "external audit record is missing")
    execution = bundle.get("execution")
    require(isinstance(execution, dict), "external audit execution is missing")
    provenance = bundle.get("provenance")
    require(isinstance(provenance, dict), "external audit provenance is missing")
    git = provenance.get("git")
    require(isinstance(git, dict), "external audit Git provenance is missing")
    identity = result.get("manuscript_identity")
    require(isinstance(identity, dict), "external manuscript identity is missing")
    readiness = external.get("readiness")
    require(isinstance(readiness, dict), "external readiness is missing")

    require(external.get("schema") == "agnxiv.external-run/1", "external schema mismatch")
    require(external.get("status") == "needs_review", "external status is not conservative")
    require(external.get("error") is None, "external execution records an error")
    require(readiness.get("ready") is True, "external execution was not ready")
    require(identity.get("arxiv_id") == EXTERNAL_ARXIV_ID, "external arXiv mismatch")
    require(
        identity.get("sha256") == EXTERNAL_MANUSCRIPT_SHA256
        and identity.get("expected_sha256") == EXTERNAL_MANUSCRIPT_SHA256
        and identity.get("identity_verified") is True,
        "external manuscript identity is not verified",
    )
    require(
        git.get("commit") == EXTERNAL_REPOSITORY_COMMIT and git.get("dirty") is False,
        "external repository identity mismatch",
    )
    require(
        execution.get("returncode") == 0
        and execution.get("source_unchanged") is True
        and execution.get("artifacts_unchanged") is True,
        "external execution integrity mismatch",
    )
    require(
        bundle.get("observation_method") == "explicit_regex",
        "external observation method mismatch",
    )
    require(
        bundle.get("provisional_verdict") == "CONTRADICTED",
        "external provisional verdict mismatch",
    )
    require(
        record.get("verdict") == "UNABLE_TO_VERIFY",
        "external final verdict is not conservative abstention",
    )
    require(
        record.get("expected") == 0.51 and record.get("observed_mean") == 0.504,
        "external measured evidence mismatch",
    )
    return {
        "arxiv_id": identity["arxiv_id"],
        "manuscript_sha256": identity["sha256"],
        "repository_commit": git["commit"],
        "final_verdict": record["verdict"],
    }


def authorize_assets(
    *,
    candidate_commit: str,
    tag: str,
    asset_metadata_path: Path,
    download_dir: Path,
) -> dict:
    metadata = json.loads(asset_metadata_path.read_text(encoding="utf-8"))
    require(isinstance(metadata, list), "asset metadata is not a list")
    names = [asset.get("name") for asset in metadata]
    require(len(names) == len(set(names)), "duplicate release asset name")
    require(set(names) == EXPECTED_RELEASE_ASSETS, "release asset set mismatch")
    require(
        all(asset.get("state") == "uploaded" for asset in metadata),
        "release asset upload is not complete",
    )

    downloaded = {path.name for path in download_dir.iterdir() if path.is_file()}
    require(downloaded == EXPECTED_RELEASE_ASSETS, "downloaded asset set mismatch")
    metadata_by_name = {asset["name"]: asset for asset in metadata}
    for name in EXPECTED_RELEASE_ASSETS:
        require(
            metadata_by_name[name].get("size") == (download_dir / name).stat().st_size,
            f"GitHub metadata size mismatch for {name}",
        )

    manifest_path = download_dir / "agnxiv-v0.2.0-release-manifest.json"
    manifest = load_object(manifest_path, "release manifest")
    require(manifest.get("schema") == "agnxiv.release/1", "manifest schema mismatch")
    require(manifest.get("version") == "0.2.0", "manifest version mismatch")
    require(manifest.get("tag") == tag, "manifest tag mismatch")
    require(manifest.get("commit") == candidate_commit, "manifest commit mismatch")
    require(
        manifest.get("publication_state") == "draft-until-asset-reverification",
        "manifest publication state mismatch",
    )
    acceptance = manifest.get("acceptance", {})
    require(acceptance.get("final_verdict") == "UNABLE_TO_VERIFY", "unsafe verdict")
    require(acceptance.get("false_pass") is False, "false-pass flag is not false")

    artifacts = manifest.get("artifacts")
    require(isinstance(artifacts, list), "manifest artifacts are not a list")
    artifact_names = [item.get("name") for item in artifacts]
    require(len(artifact_names) == len(set(artifact_names)), "duplicate manifest artifact")
    require(
        set(artifact_names) == EXPECTED_MANIFEST_ARTIFACTS,
        "manifest artifact set mismatch",
    )
    for item in artifacts:
        path = download_dir / item["name"]
        require(path.stat().st_size == item.get("size"), f"manifest size mismatch: {path.name}")
        require(sha256(path) == item.get("sha256"), f"manifest hash mismatch: {path.name}")

    parity = load_object(
        download_dir / "agnxiv-v0.2.0-artifact-parity.json",
        "artifact parity report",
    )
    require(parity.get("schema") == "agnxiv.artifact-parity/1", "parity schema mismatch")
    require(parity.get("passed") is True, "artifact parity did not pass")
    require(parity.get("byte_identical") is True, "artifact wheels are not identical")
    require(parity.get("commit") == candidate_commit, "parity report commit mismatch")
    require(
        parity.get("checkout_wheel", {}).get("sha256")
        == sha256(download_dir / "agnxiv-0.2.0-py3-none-any.whl"),
        "parity report wheel hash mismatch",
    )
    require(
        parity.get("sdist", {}).get("sha256")
        == sha256(download_dir / "agnxiv-0.2.0.tar.gz"),
        "parity report sdist hash mismatch",
    )
    external = load_object(
        download_dir / "agnxiv-v0.2.0-external-audit.json",
        "external audit",
    )
    external_summary = authorize_external_audit(external)

    return {
        "authorized": True,
        "candidate_commit": candidate_commit,
        "tag": tag,
        "release_assets": sorted(EXPECTED_RELEASE_ASSETS),
        "verified_payloads": sorted(EXPECTED_MANIFEST_ARTIFACTS),
        "external_audit": external_summary,
    }


def valid_fixture(root: Path, candidate: str, tag: str) -> tuple[Path, Path, Path]:
    asset_dir = root / "assets"
    asset_dir.mkdir()
    payloads = {
        "agnxiv-0.2.0-py3-none-any.whl": b"wheel-payload\n",
        "agnxiv-0.2.0.tar.gz": b"sdist-payload\n",
    }
    external = {
        "schema": "agnxiv.external-run/1",
        "status": "needs_review",
        "error": None,
        "readiness": {"ready": True},
        "result": {
            "manuscript_identity": {
                "arxiv_id": EXTERNAL_ARXIV_ID,
                "sha256": EXTERNAL_MANUSCRIPT_SHA256,
                "expected_sha256": EXTERNAL_MANUSCRIPT_SHA256,
                "identity_verified": True,
            },
            "bundle": {
                "record": {
                    "verdict": "UNABLE_TO_VERIFY",
                    "expected": 0.51,
                    "observed_mean": 0.504,
                },
                "execution": {
                    "returncode": 0,
                    "source_unchanged": True,
                    "artifacts_unchanged": True,
                },
                "provenance": {
                    "git": {
                        "commit": EXTERNAL_REPOSITORY_COMMIT,
                        "dirty": False,
                    }
                },
                "observation_method": "explicit_regex",
                "provisional_verdict": "CONTRADICTED",
            },
        },
    }
    payloads["agnxiv-v0.2.0-external-audit.json"] = (
        json.dumps(external, sort_keys=True).encode()
    )
    for name, payload in payloads.items():
        (asset_dir / name).write_bytes(payload)
    parity = {
        "schema": "agnxiv.artifact-parity/1",
        "commit": candidate,
        "passed": True,
        "byte_identical": True,
        "checkout_wheel": {"sha256": hashlib.sha256(payloads["agnxiv-0.2.0-py3-none-any.whl"]).hexdigest()},
        "sdist": {"sha256": hashlib.sha256(payloads["agnxiv-0.2.0.tar.gz"]).hexdigest()},
    }
    parity_payload = json.dumps(parity, sort_keys=True).encode()
    payloads["agnxiv-v0.2.0-artifact-parity.json"] = parity_payload
    (asset_dir / "agnxiv-v0.2.0-artifact-parity.json").write_bytes(parity_payload)
    manifest = {
        "schema": "agnxiv.release/1",
        "version": "0.2.0",
        "tag": tag,
        "commit": candidate,
        "publication_state": "draft-until-asset-reverification",
        "artifacts": [
            {
                "name": name,
                "size": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
            for name, payload in payloads.items()
        ],
        "acceptance": {"final_verdict": "UNABLE_TO_VERIFY", "false_pass": False},
    }
    manifest_path = asset_dir / "agnxiv-v0.2.0-release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
    metadata = [
        {"name": name, "state": "uploaded", "size": (asset_dir / name).stat().st_size}
        for name in sorted(EXPECTED_RELEASE_ASSETS)
    ]
    metadata_path = root / "asset-metadata.json"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    return metadata_path, manifest_path, asset_dir


def run_preflight_matrix() -> dict:
    candidate = "a" * 40
    accepted = false_passes = false_rejects = 0
    total = 0
    for confirm_ok, format_ok, head_ok, state, target_ok in itertools.product(
        (False, True),
        (False, True),
        (False, True),
        ("absent", "draft", "tag_only", "published"),
        (False, True),
    ):
        total += 1
        supplied = candidate if format_ok else "not-a-commit"
        branch_head = supplied if head_ok else "b" * 40
        target = None if state == "absent" and target_ok else (
            supplied if target_ok else "c" * 40
        )
        expected = (
            confirm_ok
            and format_ok
            and head_ok
            and state in {"absent", "draft", "tag_only"}
            and ((state == "absent" and target is None) or (state != "absent" and target == supplied))
        )
        try:
            authorize_preflight(
                confirmation=CONFIRMATION if confirm_ok else "publish",
                candidate_commit=supplied,
                branch_head=branch_head,
                release_state=state,
                target_commit=target,
            )
            observed = True
            accepted += 1
        except GateError:
            observed = False
        false_passes += observed and not expected
        false_rejects += expected and not observed
    return {
        "total_cases": total,
        "accepted_controls": accepted,
        "rejected_cases": total - accepted,
        "false_passes": false_passes,
        "false_rejects": false_rejects,
    }


def run_asset_matrix() -> dict:
    candidate, tag = "a" * 40, "v0.2.0"
    accepted = false_passes = false_rejects = 0
    total = 0
    for bits in itertools.product((False, True), repeat=14):
        total += 1
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata_path, manifest_path, asset_dir = valid_fixture(root, candidate, tag)
            metadata = json.loads(metadata_path.read_text())
            manifest = json.loads(manifest_path.read_text())
            external_path = asset_dir / "agnxiv-v0.2.0-external-audit.json"
            external = json.loads(external_path.read_text())
            if not bits[0]:
                (asset_dir / "unexpected.bin").write_bytes(b"extra")
                metadata.append({"name": "unexpected.bin", "state": "uploaded", "size": 5})
            if not bits[1]:
                metadata[0]["state"] = "new"
            if not bits[2]:
                metadata[0]["size"] += 1
            if not bits[3]:
                manifest["schema"] = "agnxiv.release/0"
            if not bits[4]:
                manifest["tag"] = "v0.2.0-stale"
            if not bits[5]:
                manifest["commit"] = "b" * 40
            if not bits[6]:
                manifest["publication_state"] = "public"
            if not bits[7]:
                manifest["artifacts"] = manifest["artifacts"][:-1]
            if not bits[8]:
                external["status"] = "complete"
            if not bits[9]:
                manifest["artifacts"][0]["sha256"] = "0" * 64
            parity_path = asset_dir / "agnxiv-v0.2.0-artifact-parity.json"
            parity = json.loads(parity_path.read_text())
            if not bits[10]:
                parity["commit"] = "b" * 40
            if not bits[11]:
                parity["checkout_wheel"]["sha256"] = "0" * 64
            if not bits[12]:
                external["result"]["bundle"]["record"]["verdict"] = "VERIFIED"
            if not bits[13]:
                external["result"]["manuscript_identity"]["arxiv_id"] = "2604.15702v1"
                external["result"]["bundle"]["provenance"]["git"]["commit"] = "b" * 40
            external_path.write_text(
                json.dumps(external, sort_keys=True),
                encoding="utf-8",
            )
            for item in metadata:
                if item["name"] == external_path.name:
                    item["size"] = external_path.stat().st_size
            for item in manifest["artifacts"]:
                if item["name"] == external_path.name:
                    item["size"] = external_path.stat().st_size
                    item["sha256"] = sha256(external_path)
            parity_path.write_text(json.dumps(parity, sort_keys=True), encoding="utf-8")
            for item in manifest["artifacts"]:
                if item["name"] == parity_path.name:
                    item["size"] = parity_path.stat().st_size
                    item["sha256"] = sha256(parity_path)
            manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
            for item in metadata:
                if item["name"] == manifest_path.name:
                    item["size"] = manifest_path.stat().st_size
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            expected = all(bits)
            try:
                authorize_assets(
                    candidate_commit=candidate,
                    tag=tag,
                    asset_metadata_path=metadata_path,
                    download_dir=asset_dir,
                )
                observed = True
                accepted += 1
            except GateError:
                observed = False
            false_passes += observed and not expected
            false_rejects += expected and not observed
    return {
        "total_cases": total,
        "accepted_controls": accepted,
        "rejected_cases": total - accepted,
        "false_passes": false_passes,
        "false_rejects": false_rejects,
    }


def run_matrix(output: Path) -> dict:
    report = {
        "schema": "agnxiv.release-publication-gate/1",
        "preflight": run_preflight_matrix(),
        "postdraft_assets": run_asset_matrix(),
    }
    report["overall_passed"] = all(
        section["false_passes"] == 0 and section["false_rejects"] == 0
        for section in (report["preflight"], report["postdraft_assets"])
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser()
    sub = root.add_subparsers(dest="command", required=True)
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--confirmation", required=True)
    preflight.add_argument("--candidate", required=True)
    preflight.add_argument("--branch-head", required=True)
    preflight.add_argument("--release-state", required=True)
    preflight.add_argument("--target-commit")
    assets = sub.add_parser("assets")
    assets.add_argument("--candidate", required=True)
    assets.add_argument("--tag", required=True)
    assets.add_argument("--asset-metadata", type=Path, required=True)
    assets.add_argument("--download-dir", type=Path, required=True)
    matrix = sub.add_parser("matrix")
    matrix.add_argument(
        "--output",
        type=Path,
        default=Path("results/v020_release_publication_gate/results.json"),
    )
    return root


def main() -> None:
    args = parser().parse_args()
    try:
        if args.command == "preflight":
            report = authorize_preflight(
                confirmation=args.confirmation,
                candidate_commit=args.candidate,
                branch_head=args.branch_head,
                release_state=args.release_state,
                target_commit=args.target_commit,
            )
        elif args.command == "assets":
            report = authorize_assets(
                candidate_commit=args.candidate,
                tag=args.tag,
                asset_metadata_path=args.asset_metadata,
                download_dir=args.download_dir,
            )
        else:
            report = run_matrix(args.output)
        print(json.dumps(report, indent=2, sort_keys=True))
    except GateError as error:
        print(json.dumps({"authorized": False, "reason": str(error)}, sort_keys=True))
        raise SystemExit(1) from error
    if report.get("overall_passed") is False:
        raise SystemExit(1)


if __name__ == "__main__":
    main()


