# v0.2.0 exact-head quality-gate repair

Date: 2026-12-04 UTC

## Preserved failure

After the 2026-12-04 default-branch checkpoint was merged into the persistent
release branch, three exact-head workflows failed closed:

- `test` run `47255138554`;
- `production-gate` run `47255138515`; and
- `release` run `47255138306`.

The service-image, security, evidence-integrity, sandbox-boundary,
external-paper, and release-candidate workflows succeeded on the same head.
The three failures shared one pre-test quality gate: Ruff reported an
unsorted import block in `tests/test_v020_final_machine_readiness.py`.  The
release workflow therefore skipped artifact construction and publication.
This is retained as a fail-closed launch result rather than described as a
successful exact-head candidate.

## Repair

The only code change removes the extra separator inside that import block.
No scientific rule, verdict, evidence record, candidate byte, release policy,
or authorization state changes.

Local verification on the repaired tree:

- repository-wide Ruff target: passed;
- release contract: `release contract valid for v0.2.0`;
- focused final-machine-readiness tests: 4/4 passed;
- complete test suite: 425/425 passed, including all three deterministic
  artifact-parity tests; and
- `git diff --check`: passed.

## Product consequence and boundary

This repair restores reachability of the three blocked exact-head gates.  It
does not itself prove those hosted gates green, authorize release, supply the
pending independent human security review, merge PR #50, create a tag, publish
to PyPI, or deploy a service.  `release_authorized=false` remains binding.
