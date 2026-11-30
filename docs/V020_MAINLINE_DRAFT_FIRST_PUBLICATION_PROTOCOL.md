# Frozen protocol: mainline draft-first publication

Date frozen: 2026-11-30 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Parent candidate: `75922cef568d00ac2e3a1413a3b6a46a1e562123`

## Product question

After a reviewed pull request is merged, can the default-branch release path
publish v0.2.0 without exposing an unverified public asset set or becoming
unrecoverable if verification fails after the tag is created?

The current mainline workflow builds and attests assets, creates an annotated
tag, and immediately creates a public GitHub Release.  The independently
audited manual workflow is safer: it creates a draft, re-downloads every
asset, verifies the downloaded bytes, and only then removes draft status.

## Frozen repair

The default `release.yml` path must:

1. retain its requirements for a cryptographically verified main commit and a
   merged pull request into `main`;
2. revalidate that `main` has not advanced before any publication mutation;
3. create or repair an annotated tag targeting exactly the validated commit;
4. create or repair a **draft** release and upload a closed asset set;
5. query GitHub's release-asset API and reject duplicate, missing, extra,
   incomplete, or size-mismatched assets;
6. re-download every asset through the release API;
7. parse a closed `SHA256SUMS` grammar, reject duplicate or unsafe paths, and
   hash-check every non-checksum asset;
8. bind the release manifest to the exact version, tag, commit, Python
   distributions, fixed service inputs, and all release-critical gate states;
9. clean-install and exercise the re-downloaded wheel; and
10. publish only after every preceding check succeeds.

If a prior attempt leaves a same-commit draft, the next run must repair and
reverify it.  A public release, a tag-only state, or any draft/tag targeting a
different commit must fail closed rather than be overwritten.

The publish job must use the existing protected `agnxiv-release` environment.

## Prospectively frozen adversarial checks

The primary verifier and a zero-production-import audit must independently
reject every member of these families while accepting the exact valid
control:

- missing, extra, duplicate, incomplete, or size-mismatched release assets;
- missing, duplicate, malformed, traversal, absolute, or wrong checksum rows;
- modified asset bytes after checksums are generated;
- manifest schema, version, tag, commit, distribution-set, service-input, or
  release-gate substitutions;
- stale `main`, wrong tag target, public-release overwrite, and tag-only
  partial publication states.

The workflow source must be tested to require draft creation/repair,
API re-download, independent asset verification, clean installation, and a
final draft-to-public transition in that order.

## Success gate

- zero false passes and zero false rejects in the deterministic attack matrix;
- agreement between primary and zero-import implementations;
- targeted tests and release-contract checks pass locally;
- exact-head hosted release-candidate and release workflows pass;
- no tag or release is created during this protocol run.

Any mismatch is a preserved falsification.  The protocol cannot be weakened
after outcomes are opened.

## Claim boundary

This gate validates GitHub-hosted release bytes and workflow state.  It does
not prove the honesty of GitHub, secure administrator accounts, correct
environment-review policy, PyPI publication, external adoption, or scientific
correctness of claims.  PR #50 remains draft and unmerged; merging and public
publication are not authorized by this experiment.
