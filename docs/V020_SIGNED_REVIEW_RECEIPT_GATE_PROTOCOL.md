# Frozen protocol: installed signed review-receipt gate

Date frozen: 2026-12-10 UTC

Parent durable commit:
`2494c56e13d1678660111c62086e90995b32bc24`.

This protocol is committed before implementing the signed-receipt verifier,
generating signing keys, running the adversarial matrix, or opening sealed
cases.

## Product claim

The installed `agnxiv` wheel will expose an offline command:

```text
agnxiv verify-signed-review-receipt HANDOFF RECEIPT REGISTRY --output DECISION
```

The command must atomically create a new decision file, refuse overwrite, and
return nonzero on every rejected input. It must verify all existing structural
handoff and receipt bindings plus:

1. a closed, content-addressed reviewer registry bound to the exact handoff;
2. active reviewer ID, display name, review scope, and Ed25519 key ID;
3. the registry public key's computed key ID;
4. a single canonical Ed25519 signature over the complete receipt body; and
5. exact receipt-to-registry reviewer and key binding.

The authenticated receipt schema is
`agnxiv.independent-security-review-receipt/2`; the registry schema is
`agnxiv.independent-security-reviewer-registry/1`; and the decision schema is
`agnxiv.independent-security-review-receipt-decision/2`.

An accepted signature establishes only possession of a registry-listed key
over the exact receipt bytes. It must not claim that the registry is
owner-approved, that the signer is competent or independent in the real
world, that the review is scientifically correct, or that release is
authorized. Every accepted decision must retain
`release_authorized=false` and explicit external blockers.

The existing unsigned structural command and schema remain supported and
unchanged.

## Frozen adversarial evaluation

Generate two ephemeral Ed25519 reviewers and two valid signed controls
(`approved`, `changes_required`). Before opening outcomes, generate a
deterministic matrix with at least 1,024 attacks spanning equally represented
families:

- candidate, handoff, and review-bundle substitution;
- registry digest, handoff binding, schema, and field-set mutation;
- reviewer ID, display-name, key-ID, status, and scope substitution;
- public-key substitution, malformed PEM, non-Ed25519 key, and key-ID drift;
- receipt-body mutation after signing;
- signature removal, truncation, malformed base64, random replacement, and
  cross-reviewer replay;
- duplicate reviewer IDs or key IDs;
- unsigned receipt downgrade and authorization-field injection; and
- reviewed-artifact, attack-class, findings, independence, and decision
  mutation inherited from the structural gate.

The required outcome is zero false passes, zero false rejects on both controls,
and zero disagreements with a zero-primary-import checker. Normal and
optimized Python outputs must be byte-identical.

## Installed-wheel gate

Build the 0.2.0 wheel, install it with the `sign` extra into a clean virtual
environment, and run one valid control plus sealed attacks through the
installed console command outside the source checkout. Source and wheel
decisions must be byte-identical. Missing `cryptography` support must fail
closed with actionable remediation and must still produce an atomic decision.

## Sealed cases

The following are not to be executed until the protocol commit is durable:

1. a valid receipt signed by the second active reviewer;
2. the first reviewer's signature replayed under the second reviewer ID;
3. an active reviewer changed to revoked after signing;
4. a valid signature over a receipt whose findings change by one byte; and
5. a registry with a valid digest but duplicate key IDs.

## Falsification and release boundaries

Any false pass, false reject, optimized-mode divergence, source/wheel
disagreement, overwrite, partial output, or missing fail-closed decision
rejects the gate. Negative results are preserved.

This run may not create a real reviewer identity, approve the registry, perform
the human review, merge PR #50, create a tag or release, publish a package,
deploy a service, or set `release_authorized=true`.
