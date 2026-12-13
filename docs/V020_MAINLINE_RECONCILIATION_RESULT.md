# v0.2.0 mainline reconciliation result

Date: 2026-11-29 UTC

## Purpose

Draft PR #50 was conflicted against current `main`.  Because conflict-free
exact-head validation is a release gate, this run reconstructed the merge from
candidate head `331669416619ae6a1dfeb9bffdd45a69f9bffeae` and main head
`252e6980de984c0a0d4b487976ad4da66fadd187` without merging the PR, creating a
tag, publishing a package, or deploying a service.

## Conflict resolution

Six paths required semantic resolution:

- `CHANGELOG.md`: retained the bounded v0.2.0 candidate record and incorporated
  mainline v0.1.0 infrastructure and scientific-validation history;
- `docs/PRODUCTION_READINESS.md`: retained the authority/gossip threat-model
  gates and incorporated mainline's frozen external false-pass, centrality,
  and historical-environment results;
- `src/agnxiv/hosted_runner.py`: retained candidate verdict gating and
  incorporated mainline ephemeral-worker boundary attestation;
- `tests/test_auto.py`: retained workflow-scoped environment abstention tests
  and incorporated statement-diverse central-claim ranking;
- `tests/test_environment.py`: retained scoped-environment ambiguity tests and
  incorporated lockfile precedence across Conda manifests;
- `tests/test_service_hardening.py`: retained worker-result validation and
  incorporated publication-registry binding tests.

No conflict was resolved by dropping one complete side.

## Release-contract defects found and repaired

The newly inherited mainline contract exposed three independent candidate
defects:

1. project metadata declared 0.2.0 while `agnxiv.__version__` still reported
   0.1.0;
2. the candidate had no versioned `docs/releases/v0.2.0.md`; and
3. the research-history workflow persisted checkout credentials.

The runtime version now matches project metadata, bounded candidate release
notes are present, and the history workflow uses `persist-credentials: false`
with an explicit step-scoped GitHub token header only for its two push
attempts.  `scripts/check_release_contract.py` now reports:

```text
release contract valid for v0.2.0
```

## Local validation

- 379/379 tests outside the build-frontend-dependent artifact-parity file
  passed.
- The two artifact-parity tests not requiring the unavailable `build` module
  passed.
- The merged conflict paths and release-contract tests passed 45/45.
- Targeted Ruff checks and Python byte-compilation passed.

The one remaining local test requires the separately pinned `build==1.3.0`
frontend, which is installed by hosted CI but absent from this runner.  It was
not skipped or relabelled as passing.  Exact-head hosted validation must run
the complete suite, including deterministic sdist/wheel reconstruction,
before the reconciliation gate is closed.

## Hosted falsification and repair

Exact-head release workflow run `46237264267` falsified the assumption that
the generic release path used the same frozen build backend as the candidate
and test workflows. Its release contract and Ruff checks passed, and pytest
reported 381 passes before the remaining artifact-parity test attempted an
isolated rebuild. That rebuild refused to proceed because `pyproject.toml`
requires `hatchling==1.33.0` while `.github/workflows/release.yml` installed
the stale `hatchling==1.27.0` pin.

The generic release workflow now installs the exact backend required by the
project and independently frozen by the artifact-parity protocol:
`build==1.3.0` with `hatchling==1.33.0`. The failed run remains negative
evidence; this repair is not considered validated until a new exact-head
hosted release run completes the full test and reproducible-build sequence.

Exact-head release workflow run `46254088416` confirmed the backend repair:
the complete release-critical quality suite passed, including 382/382 tests
and the isolated artifact-parity rebuild. Both reproducible build passes then
succeeded, but the next validator exposed a second stale tool pin:
`twine==6.1.0` rejected the backend's standards-compliant Metadata 2.5 output.
Twine's upstream changelog records Metadata 2.5 support in 7.0.0, so the
validator is now frozen at `twine==7.0.0`. This second failed run is also
preserved as negative evidence and requires another exact-head validation.

## Claim boundary

This reconciliation removes a branch-integration blocker and strengthens the
candidate's release contract.  It is not independent human review, release
authorization, a public tag, a PyPI publication, or a live deployment.  PR
#50 must remain draft and unmerged until its remaining gates are reviewed.
