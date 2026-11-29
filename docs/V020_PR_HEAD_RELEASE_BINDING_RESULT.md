# v0.2.0 PR-head release-binding result

Date: 2026-11-29 UTC

Frozen protocol commit:
`51ff9c9e978bd13ce5ee7fab9c1ee04f6e1eb4d0`

## Negative result

The exact-head candidate workflow was green but its evidence was not
publishable for the persistent release branch.

- PR head: `29cfd5797486569c52e54911e1bd6c027bba653f`
- Hosted run: `46269173351`
- Candidate artifact ID: `15312898706`
- Candidate ZIP SHA-256:
  `7872cda78936ffc48d9471dbb33a5588b4964f78294352a8edf4bbba71778ebe`
- Independent-review artifact ID: `15312834488`
- Independent-review ZIP SHA-256:
  `87df5ccf85e62d52c14c316dd9fc61aa4a2af1699c4a6b922e0b5b7e11087f02`
- Embedded candidate commit:
  `4eb73299b152f8d692344527c512bd1a9faffab8`

The workflow used `${{ github.sha }}` under a `pull_request` trigger. GitHub
therefore supplied its synthetic merge ref. The manual publication gate
correctly requires candidate equality with the current persistent branch head,
so the artifact could not authorize `v0.2.0` publication despite every hosted
job being green. The negative artifact and its hashes are preserved.

## Repair

The workflow now defines one canonical candidate identity at job scope:

- `pull_request`: `${{ github.event.pull_request.head.sha }}`;
- `push` and `workflow_dispatch`: `${{ github.sha }}`.

`actions/checkout` is explicitly pinned to that identity. A post-checkout
verifier independently resolves the event identity, checks the actual Git
checkout, and emits a machine-readable report. Artifact parity, the release
manifest, and all three reviewer-bundle checks inherit the same immutable
candidate value. The identity report is preserved in the hosted candidate
artifact.

## Falsification evidence

The primary event matrix and a zero-production-import independent audit each
evaluated 24 cases across pull-request, push, and manual-dispatch contexts:

- accepted valid controls: 3/3;
- rejected mismatched or malformed cases: 21/21;
- false passes: 0;
- false rejects: 0.

The independent static audit also proves:

- exactly one workflow candidate definition exists;
- checkout uses that definition;
- the post-checkout equality check is present;
- the identity report is retained; and
- raw `github.sha` is not reused as a second PR identity.

Deterministic local evidence:

- primary matrix SHA-256:
  `eeac90d2ccf15683f46e1968db033fc210f734e4798ccbbc5da4708fe9407491`;
- independent audit SHA-256:
  `c2119abaeefd3c72d6be76079febce42aeefb005ebf4e75aca5a6b0c00af341d`.

All 386 repository tests, whole-repository Ruff, and Python compilation pass.
The run also corrected the executable modes of the two pre-existing
publication-gate scripts so their checked-in shebang contract is lint-clean. A
fresh hosted artifact must still demonstrate that its embedded candidate
commit equals the new durable branch head before the production-readiness item
can close.

## Claim boundary

This repair proves source-identity consistency for release-candidate evidence.
It does not authorize merging PR #50, creating a tag, publishing a GitHub
Release or PyPI package, claiming a live deployment, or treating the external
paper's provisional numeric contradiction as a definitive scientific verdict.
