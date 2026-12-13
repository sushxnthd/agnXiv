# Frozen protocol: v0.2.0 final machine-readiness decision

Date frozen: 2026-12-04 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Candidate under decision:
`3434886677cdace262a0ebbc84a4adf85b942bbf`

## Purpose

The earlier release-freeze packet correctly reported
`machine_release_ready=false` because exact artifact bytes were unavailable.
Those exact-head bytes and the hosted offline wheelhouse now exist.  This
protocol freezes a new decision that distinguishes automated release evidence
from human authorization; it does not retroactively modify the earlier
negative result.

## Frozen automated acceptance conditions

The primary verifier and an independent zero-primary-import checker must both
require all of the following:

1. PR #50 is open, draft, mergeable, unmerged, and points to the exact
   candidate above at the observation time.
2. The complete expected set of 17 pull-request workflows is present exactly
   once at that candidate, with every run completed successfully.
3. The exact release-candidate artifact is GitHub artifact `15766191089`, is
   unexpired, and has SHA-256
   `a4b9dfdf86d2f33f184a744f57fafa07e706d1923762fc3c68a09bc58507b782`.
4. The exact independent-review artifact is GitHub artifact `15763769298`, is
   unexpired, and has SHA-256
   `9baaf9a9262efb66445ecbf980016b5a4daa260cb7a43accd06b90fbc513c429`.
5. A fresh byte audit binds both artifacts to the candidate, matches 43/43
   wheel and sdist Python modules, reproduces both pinned external identities,
   retains both real outcomes as `UNABLE_TO_VERIFY`, and reports 0/192 stress
   false passes and 0/32 control false rejects.
6. The exact offline-wheelhouse artifact is GitHub artifact `15764533959`, is
   unexpired, and has SHA-256
   `73ddd2aa61bb495188dbb81bb38ac28586f40b78f0cf86f9d8171d80ed980201`.
7. Its closed inner wheelhouse has SHA-256
   `fab1d18989de3d4fbd23cb9e8a748ec3f80db413e15d56f558ecebc02c3a29e4`,
   binds the candidate and CPython 3.11/Linux/x86_64 target, contains the exact
   frozen project/version closure, and was installed with the package index
   disabled.  `pip check`, version, CLI help, and `agnxiv doctor` must pass.
8. The wheelhouse mutation matrix contains 192 attacks across digest,
   constraints, source-distribution injection, wheel omission, runtime, and
   commit identity, with zero false passes.
9. The public releases list contains no `v0.2.0`; publication remains absent.

If every automated condition passes, `machine_release_ready` must be true and
`machine_blockers` empty.  This is a product-gate statement about the frozen
candidate, not permission to publish it.

## Frozen authorization rule

Independent human security review remains a separate authorization gate.
With review pending, the decision must report:

```text
machine_release_ready = true
release_authorized = false
publication_blockers = ["independent_human_security_review_pending"]
```

No script may infer human approval from hosted CI, machine audit output,
repository ownership, or this protocol.  Even a synthetic approved-review
control must leave `release_authorized=false`; actual publication requires an
explicit owner action outside this automation.

## Adversarial matrix

Both implementations must reject mutations to schema/version; candidate or
protocol identity; PR state; workflow closure/status/head/identity; artifact
IDs/digests/expiry/head; byte-audit binding, parity, external identities,
verdicts, attacks, or controls; wheelhouse target, project closure, no-index
status, install checks, doctor result, or stress matrix; release absence; and
human-review state.  The independent checker must contain no optimizable
`assert` statements and normal and `python -O` outputs must be byte-identical.

## Boundaries

This decision is limited to the recorded Linux x86_64 CPython 3.11 candidate,
the pinned public paper/repository example, and the exact downloaded bytes.
It does not establish macOS, Windows, other architectures or Python ABIs,
arbitrary-host Docker readiness, scientific truth, independent reviewer
competence, protected-environment governance, deployment, adoption, or
production operation.  It creates no tag, release, merge, publication, or
deployment.
