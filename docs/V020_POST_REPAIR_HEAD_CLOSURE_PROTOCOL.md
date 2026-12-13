# Frozen protocol: v0.2.0 post-repair head closure

Date frozen: 2026-12-13 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Head under audit: `076a43b3d3391425718e11e054e66f2bc57e222e`

Prior machine-ready candidate: `aa57bc4c4aa05ee2c0c7433c55c1ed648c94fbc3`

## Question

The prior exact-byte closure established machine readiness for `aa57bc4`.  A
subsequent one-line Ruff repair advanced the persistent branch to `076a43b`.
All 17 pull-request workflows are green at the repaired head, but workflow
success alone does not prove that the newly emitted release artifacts preserve
the previous byte-level claims.  Can an independent reconstruction close that
specific evidence gap without treating the repair as a release authorization?

## Frozen acceptance conditions

The audit passes only if all of the following hold:

1. PR #50 remains open, draft, and unmerged, and its observed head is exactly
   `076a43b3d3391425718e11e054e66f2bc57e222e`.
2. The exact set of 17 expected pull-request workflows is present once each at
   that head and every run completed successfully.
3. The release-candidate, independent-review, and offline-wheelhouse artifacts
   are downloaded from those exact runs, are unexpired, and each downloaded ZIP
   matches GitHub's declared SHA-256.
4. The candidate and review artifacts bind version `0.2.0` and the exact audited
   head; the wheel and sdist contain identical Python-module bytes; and the
   pinned external paper/repository identities reconstruct exactly.
5. The real external workflow remains conservative: completed execution may be
   recorded, but a final `VERIFIED` or `CONTRADICTED` verdict is an audit failure.
6. The independent candidate-bundle checker and its adversarial matrix report
   zero false passes and accept all frozen valid controls.
7. The wheelhouse binds the exact head and the frozen CPython 3.11/Linux/x86_64
   target, preserves the closed project set, disables the package index, and
   retains successful hosted install, `pip check`, CLI help, and doctor records.
8. A zero-production-import decision checker independently reconstructs the
   result and rejects mutations to head, workflow closure, artifact bytes,
   package parity, scientific verdict, wheelhouse identity, or publication
   state.
9. `v0.2.0` remains unpublished and the result retains exactly three external
   blockers: independent human security review, real governance authorization,
   and real owner authorization.

Any unavailable, expired, malformed, mismatched, or unsafe artifact is a
preserved failure.  The audit must not substitute older `aa57bc4` bytes for the
post-repair head.

## Interpretation boundary

A pass establishes only exact machine closure for the post-repair branch head.
It does not rename `076a43b` as an approved release candidate, approve the Ruff
repair, establish reviewer independence or competence, prove governance or key
custody, authorize release, or justify a merge, tag, publication, submission,
or deployment.  A failure does not invalidate the earlier bounded `aa57bc4`
result; it records that the newer head lacks equivalent evidence.
