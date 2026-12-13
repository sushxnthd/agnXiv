# Frozen protocol: signed-review registry trust anchor

Date: 2026-12-11 UTC

Status: frozen before implementation or outcome inspection.

## Falsification target

The installed signed-review verifier currently validates a self-hash on the
reviewer registry, checks the handoff digest, and verifies the receipt with a
key contained in that same supplied registry. A coherent attacker can therefore
replace the registry, recompute its self-hash, add an attacker-controlled key,
and sign a structurally valid receipt. The current gate proves key possession
relative to supplied bytes; it does not authenticate who was authorized to
review the candidate.

This protocol tests that exact registry-substitution attack. It does not treat
malformed-registry rejection as evidence against a coherent substitution.

## Frozen repair

Signed verification must require an independently supplied expected reviewer-
registry SHA-256 commitment. The verifier must:

1. require a lowercase 64-hex expected digest;
2. validate the registry's closed schema and canonical self-hash;
3. compare the validated registry digest with the expected digest before
   accepting any reviewer identity or key;
4. bind the accepted digest into the exported decision; and
5. retain `release_authorized=false` regardless of receipt outcome.

The installed CLI must expose the commitment as the required
`--expected-registry-sha256` option. The expected digest is a trust anchor and
must not be inferred from the untrusted registry file.

## Prospective matrix

Use deterministic Ed25519 fixtures and the exact v0.2.0 review handoff.

- 32 coherent full-registry substitutions: each attack creates a fresh key,
  replaces the reviewer registry with a closed, correctly self-hashed registry,
  creates a matching signed receipt, and preserves all handoff, bundle, scope,
  checklist, and decision fields.
- 32 stale-registry rollback attacks: each attack starts from a formerly valid
  registry, revokes the reviewer in the trusted current registry, then supplies
  the stale active registry and a valid old-key receipt while the expected
  commitment names the current registry.
- 32 expected-digest substitutions with otherwise valid controls.
- 32 malformed expected commitments.
- two valid controls, one for each existing reviewer decision.

Frozen success criteria:

- the pre-repair gate accepts all 64 coherent substitution/rollback attacks;
- the repaired gate accepts zero of 128 attacks;
- both controls are accepted;
- every accepted decision contains the exact expected registry digest and
  `release_authorized=false`;
- an independent checker with no production imports reproduces every decision;
- source and clean-wheel CLI decisions are byte-identical; and
- a missing or malformed expected commitment fails closed with an atomic audit
  decision.

## Sealed cases

1. a lexicographically last coherent attacker registry;
2. a stale registry whose key remains cryptographically valid after revocation;
3. a correct registry with a one-nibble expected-digest mutation;
4. an uppercase expected digest; and
5. a valid second-reviewer control.

## Claim boundary

Passing this protocol establishes only that receipt verification is anchored to
an externally expected registry byte commitment. It does not establish how that
commitment is governed, that the named reviewer is independent or competent,
that key custody is sound, that the review findings are correct, or that a
release is authorized. A real independent human review and explicit owner
publication decision remain external blockers.
