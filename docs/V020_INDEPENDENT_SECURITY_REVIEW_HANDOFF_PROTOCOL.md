# v0.2.0 independent security-review handoff protocol

Status: prospectively frozen before implementation or evaluation.

## Question

Can agnXiv give an independent human reviewer a deterministic, commit-bound
security-review packet and reject malformed or mismatched review receipts
without allowing repository automation to authorize a release?

This protocol closes a machine-checkable handoff gap. It does **not** perform,
simulate, or certify the independent human review.

## Frozen contract

The implementation must build a canonical JSON handoff containing:

1. schema and version `0.2.0`;
2. the exact candidate commit and PR number;
3. SHA-256 digests of every in-scope security document and reviewer artifact;
4. the complete sorted member list and digest of the existing candidate review
   ZIP;
5. required reviewer attack classes and explicit residual-risk questions;
6. a receipt template bound to the candidate, handoff, and review-bundle
   digests; and
7. `release_authorized=false` and the unresolved independent-review blocker.

The verifier must accept only a closed receipt schema. A structurally accepted
receipt must include a nonempty reviewer identity, an explicit independence
statement, an `approved` or `changes_required` decision, all required attack
classes, the exact candidate/handoff/bundle bindings, at least one reviewed
artifact, and a nonempty findings summary. Unknown or duplicate checklist
entries are forbidden.

Even an accepted `approved` receipt must return `release_authorized=false`.
Publication remains a separate explicit owner action.

## Prospectively frozen evaluation

The audit will construct one valid `approved` control receipt and one valid
`changes_required` control receipt, then evaluate at least 1,024 deterministic
single- and multi-field adversarial mutations spanning:

- candidate, handoff, and bundle digest substitution;
- missing, duplicate, unknown, or incomplete attack-class coverage;
- blank or type-confused reviewer identity and findings;
- missing or false independence statements;
- unknown decisions and schema versions;
- empty, duplicated, unknown, or path-traversing reviewed-artifact names;
- extra top-level fields; and
- attempts to inject `release_authorized=true`.

Success requires zero false passes, zero false rejects on both controls,
byte-identical normal and `python -O` verifier outputs, and a primary-import-free
independent checker that recomputes every aggregate from raw case records.

## Frozen interpretation

Passing establishes only that the handoff and receipt boundaries are
deterministic, exact-commit-bound, and fail closed for the evaluated mutation
families. It cannot establish reviewer identity, independence, competence,
signature authenticity, exploit absence, deployment safety, merge approval,
or release authorization. Those limitations must remain explicit in the result
and production-readiness records.
