# v0.2.0 reviewer-registry trust-anchor falsification

Date: 2026-12-11 UTC

Status: **passed within the frozen byte-commitment scope**.

Frozen protocol commit:
`b944d77e6a146f3bebc30e9f678c555626a7cc59`.

## Falsified claim boundary

The previous signed-review gate validated a canonical self-hash on the supplied
reviewer registry and then verified a receipt with a key from those same
supplied bytes. That rejected malformed mutations, but it did not authenticate
who was authorized to review the candidate. A coherent attacker could replace
the registry, recompute its self-hash, install an attacker key, and sign a
structurally valid receipt.

Under the prospectively frozen matrix, that self-anchored rule accepted all
64/64 coherent registry-substitution and stale-registry rollback attacks. This
is a correction to the bounded zero-false-pass result reported for the earlier
mutation matrix; the raw earlier result is retained rather than rewritten.

## Repair and product consequence

The installed command now requires an independently obtained protected
commitment:

```bash
agnxiv verify-signed-review-receipt \
  handoff.json signed-receipt.json reviewer-registry.json \
  --expected-registry-sha256 "$PROTECTED_REGISTRY_SHA256" \
  --output signed-review-decision.json
```

The verifier validates the supplied registry's closed schema and canonical
self-hash, compares that digest with the expected commitment before accepting
any reviewer identity or key, and exports the accepted digest in the decision.
A missing, malformed, stale, or substituted commitment fails closed with an
atomic audit decision. Every accepted decision retains
`release_authorized=false`.

## Prospective evidence

- repaired gate: 0/128 attacks accepted;
- self-anchored legacy rule: 64/64 coherent substitution/rollback attacks
  accepted;
- controls: 2/2 accepted with zero false rejects;
- release-authorizing controls: 0/2;
- zero-primary-import checker: 128 attack cases and two controls reproduced
  with zero disagreements;
- source and clean-wheel valid decisions: byte-identical; and
- repository regression: Ruff clean and 445/445 tests passed.

Artifact commitments:

- stress corpus SHA-256:
  `0f1fe9bf556769ef49ea841430223aa3aaa7bd92dd067dd2825a7df12dd5b625`;
- independent audit SHA-256:
  `e92aa7f71c00f74efba5264765ea9ef906feba604ad3c805c9d08d4cd972bc2e`;
- clean wheel SHA-256:
  `bce85f5f5b1d5d000099cf66c92f4105eeb39025297fe1e62e4b22fc9906bbb1`;
  and
- byte-identical accepted decision SHA-256:
  `0f682b6c45ad790f59c94074f7c4da1c52deba843b7b19e1a882b23610a44088`.

## Significance and competitive boundary

This closes a concrete false-authorization path in agnXiv's release-review
workflow. It is important product-safety work, not a new cryptographic
primitive. Requiring a verifier-side trust root is established practice in TUF,
Sigstore, and SLSA. The contribution here is the falsification, regression, and
auditable integration of that principle into the candidate's exact review
gate.

## Remaining blockers

The expected digest is only a byte-level trust anchor. This result does not
establish how the commitment is provisioned or changed, who controls reviewer
keys, whether a named reviewer is independent or competent, whether findings
are correct, or whether release is authorized. A real independent human review,
governed trust-anchor provisioning, and an explicit owner publication decision
remain external blockers. No merge, tag, release, publication, or deployment is
authorized by this result.
