# v0.2.0 PR-head release-binding protocol

Date frozen: 2026-11-29 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

## Triggering falsification

Exact-head workflow run `46269173351` completed successfully for PR head
`29cfd5797486569c52e54911e1bd6c027bba653f`. Its downloaded candidate and
independent-review artifacts have GitHub transport digests
`7872cda78936ffc48d9471dbb33a5588b4964f78294352a8edf4bbba71778ebe`
and `87df5ccf85e62d52c14c316dd9fc61aa4a2af1699c4a6b922e0b5b7e11087f02`.

Both embedded reports instead bind candidate commit
`4eb73299b152f8d692344527c512bd1a9faffab8`, the synthetic pull-request
merge commit exposed as `github.sha`. The manual publication gate correctly
requires the candidate commit to equal the persistent release-branch head, so
the green artifact is not publishable evidence for `29cfd57`.

## Frozen repair

The release-candidate workflow must define one canonical candidate identity:

- on `pull_request`, `github.event.pull_request.head.sha`;
- on `push` and `workflow_dispatch`, `github.sha`.

The checkout itself must use that identity, and the workflow must assert after
checkout that `git rev-parse HEAD` equals it. Artifact parity, release manifest,
primary review, independent audit, and mutation stress evidence must all receive
the same identity. No code may be built from the synthetic merge commit while
claiming the branch head, or built from the branch head while claiming the
synthetic merge commit.

## Prospectively frozen checks

1. A static contract test rejects use of raw `${{ github.sha }}` as the
   release-candidate identity.
2. The workflow contains exactly one job-level `CANDIDATE_COMMIT` expression
   selecting PR head or event SHA.
3. `actions/checkout` is pinned to `CANDIDATE_COMMIT`.
4. An explicit post-checkout equality assertion is present.
5. Every manifest/reviewer step inherits the same job-level identity; no
   step-local candidate override remains.
6. A synthetic event matrix accepts PR-head, push, and dispatch controls and
   rejects mismatched checked-out commits with zero false passes.
7. Exact-head hosted rerun artifacts must embed the new durable branch-head
   commit, and their outer GitHub artifact digests must be preserved.

## Claim boundary

This protocol addresses release-artifact source identity only. Passing it does
not authorize a merge, tag, GitHub Release, PyPI publication, or live hosted
deployment. All existing conservative-verdict, external-paper, wheel/sdist
parity, security, and manual publication gates remain binding.
