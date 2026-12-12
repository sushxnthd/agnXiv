# v0.2.0 installed signed review-receipt gate

Date: 2026-12-10 UTC

Status: **passed within the frozen scope**.

> **2026-12-11 correction:** this scope did not include a coherent replacement
> of the reviewer registry, key, and signature. A newly frozen falsification
> accepted 64/64 such substitution/rollback attacks under the self-anchored
> rule. The raw 1,024-case result below remains valid for its mutation families,
> but its zero-false-pass claim must not be generalized to reviewer
> authorization. The installed gate now requires an independently supplied
> expected registry commitment; see
> `docs/V020_REVIEW_REGISTRY_TRUST_ANCHOR_RESULT.md`.

Frozen protocol commit:
`289af68d3015109b4466b0b66f2740520a163c9a`.

## Product consequence

The installable wheel now exposes:

```bash
agnxiv verify-signed-review-receipt \
  handoff.json signed-receipt.json reviewer-registry.json \
  --expected-registry-sha256 "$PROTECTED_REGISTRY_SHA256" \
  --output review-decision.json
```

The command verifies the complete structural receipt contract, a
content-addressed registry bound to the exact handoff, reviewer status and key
identity, and a canonical Ed25519 signature over the receipt body. It writes a
new decision atomically, refuses overwrite, and exits nonzero on rejection.

This closes the machine-verifiable key-possession gap left by the unsigned
receipt gate. It deliberately does not convert registry membership into a
claim of real-world identity, competence, independence, or review correctness.
Every accepted decision retains `release_authorized=false`.

## Prospective adversarial evidence

- 1,024 attacks across 32 equally sized mutation families;
- zero false passes;
- two valid signed controls (`approved`, `changes_required`);
- zero false rejects;
- zero disagreements with a zero-primary-import checker;
- five sealed cases, including second-reviewer acceptance, cross-reviewer
  replay, post-signing revocation, one-byte findings mutation, and duplicate
  key-ID rejection;
- normal and optimized independent-audit outputs byte-identical; and
- Ruff clean plus 439/439 repository tests passed.

The matrix covered candidate, handoff, bundle, registry, reviewer, key,
signature, authorization, checklist, artifact, findings, independence,
decision, and schema substitutions. Cross-reviewer replay, revoked keys,
malformed or non-Ed25519 keys, valid-digest duplicate registries, signature
truncation, and signed-body mutation all failed closed.

## Installed-wheel evidence

A clean Python environment installed the newly built wheel with its `sign`
extra. The installed command and source command produced byte-identical valid
decisions. The installed wheel independently rejected a sealed cross-reviewer
replay with exit code 2 and an atomic fail-closed decision.

A second clean environment installed only the core wheel, without
`cryptography`. Signed verification failed closed with actionable
`agnxiv[sign]` remediation and still wrote an atomic decision. This negative
dependency-path result is preserved.

Artifact commitments:

- stress corpus SHA-256:
  `b9e01de9cec8ef5f97965ce955eb98b8f25c1085555721934a4d7224ec3cf71a`;
- independent audit SHA-256:
  `7d8b8b9e21315ec749f6e3220dd487759191a34802f53b6db2c51ea1de63f23e`;
- wheel SHA-256:
  `6b72dcd16f34c376c55e33477ba7ec803b2ab18f50aece73d82f64217e41f1b8`;
- byte-identical accepted decision SHA-256:
  `19227da341f6a15e08fc65571e06bcf244246eeab404ca123c5b072e46fdaebe`;
- replay rejection SHA-256:
  `5bfcf86ae254a8afe72346c051e7b63da829996277479fba47b89f2a7cb8358d`;
- missing-extra decision SHA-256:
  `30579a935bc6acbaacdd25b289d900c0d1ac6f31e3f8477ef1d68ccc59b47774`.

## Boundaries

The deterministic reviewers and private keys are test fixtures, not real
reviewers. A signature proves possession of a registry-listed key over exact
receipt bytes; it does not prove who controls that key, that the registry was
independently governed, that the signer is competent or independent, or that
the review findings are correct. A real authenticated reviewer registry with
independently governed commitment, external human review, and explicit owner
authorization remain required.

No merge, tag, release, package publication, or deployment is authorized by
this result.
