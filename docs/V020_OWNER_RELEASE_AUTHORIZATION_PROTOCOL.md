# Frozen protocol: owner-signed release authorization

Date: 2026-12-11 UTC

Status: frozen before implementing the verifier or generating any stress
outcome.

## Decisive product question

The current candidate can authenticate an independently expected reviewer
registry and a signed review receipt, but every accepted decision correctly
ends with `release_authorized=false`.  The publication workflow's typed phrase
and protected environment are operational controls, not a portable,
cryptographically bound owner authorization record.

Can the installed package produce one exportable release decision that binds
the exact approved review decision, candidate commit, reviewer-registry
commitment, release tag, owner identity, owner key, and expiry without allowing
any supplied artifact to select its own trust root?

## Frozen contract

Add `agnxiv verify-owner-release-authorization`.  It accepts:

1. the exact signed-review decision JSON;
2. an owner authorization JSON signed with Ed25519;
3. an owner public-key PEM supplied through a separate path;
4. a protected expected owner-key SHA-256;
5. a protected expected owner identifier; and
6. an optional explicit UTC evaluation time for deterministic audit.

The command may emit `release_authorized=true` only when all of the following
hold:

- the review decision has the exact v2 schema and field closure;
- receipt signature and reviewer-registry binding are true;
- the review decision is `approved`;
- its only remaining publication blocker is the explicit owner authorization
  required by this gate; unresolved reviewer-independence or registry-governance
  blockers make the decision ineligible;
- its candidate commit is a valid lowercase 40-hex Git object ID and its
  reviewer-registry digest is a valid lowercase SHA-256 value;
- the owner authorization has exact field closure and schema;
- it binds the canonical SHA-256 of the entire review decision, candidate
  commit, reviewer-registry digest, version `0.2.0`, tag `v0.2.0`, and exact
  action `authorize-public-release`;
- the supplied owner key is Ed25519 and its raw-key SHA-256 equals both the
  authorization key ID and independently expected key ID;
- the authorization owner ID equals the independently expected owner ID;
- its timezone-aware authorization and expiry timestamps are ordered, the
  authorization is not from the future, and it is unexpired; and
- its signature verifies over canonical closed authorization bytes with the
  signature field removed.

Any error must atomically export a fail-closed decision with
`release_authorized=false` and a nonzero exit. Existing output must never be
overwritten.

## Frozen falsification matrix

Generate 32 cases for each attack family:

1. coherent owner-key substitution with a valid attacker signature;
2. expected-key substitution;
3. owner-identity substitution;
4. candidate-commit substitution;
5. review-decision substitution;
6. reviewer-registry substitution;
7. release-tag/version/action substitution;
8. expired authorization;
9. future authorization;
10. decision downgrade to `changes_required`;
11. decision approval with receipt-signature or registry-binding flag removed;
12. signature/body mutation.

Required outcome: 0/384 attacks accepted.  Two valid serialization/time
controls must pass, and both must bind the same exact approved decision. A
zero-primary-import checker must reproduce every classification. Source and a
clean installed wheel must produce byte-identical valid and refusal decisions.

## Product and claim boundary

A pass closes only the machine-verifiable owner-authorization format and
installed CLI gate. Fixture keys and fixture approvals are not real owner
authorization. This protocol does not authorize a merge, tag, public release,
deployment, package publication, or submission. It does not establish reviewer
independence, owner-key custody, protected-key provisioning, environment
approval, or user intent. A real independently reviewed candidate and a real
owner-signed authorization remain external actions.

## Stopping rule

Any accepted attack kills the gate. Preserve the first counterexample and keep
publication blocked. Do not weaken field closure, trust-root separation,
decision binding, expiry, or signature requirements to make controls pass.

## Pre-outcome safety clarification

Before running the frozen matrix, implementation review found that accepting a
review decision which explicitly retained reviewer-independence or
registry-governance blockers would let an owner signature erase unrelated
unresolved risk. The eligibility condition above was therefore tightened
before any outcome was generated. This is a conservative restriction, not a
rescue of a failed test; the original 12-family, 384-attack matrix and stopping
rule are unchanged.
