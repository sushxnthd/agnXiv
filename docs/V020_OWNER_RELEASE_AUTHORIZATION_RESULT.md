# v0.2.0 owner-signed release-authorization gate

Date: 2026-12-11 UTC

Status: **passed within the frozen machine-format scope; no real release is
authorized**.

Frozen protocol commit:
`f939ed81c65e5a08c57e5e4c5137ebdd303ee9a1`.

## Exact result

The installed CLI can now verify a separately anchored Ed25519 owner signature
over one exact, approved signed-review decision. The authorization binds the
candidate commit, canonical review-decision digest, reviewer-registry digest,
owner identity and key, v0.2.0 tag/action, and a bounded UTC validity window.
It fails closed, exports an atomic audit decision, and refuses to overwrite an
existing decision.

The prospectively frozen evaluation produced:

- 0/384 adversarial authorizations accepted across 12 attack families;
- 2/2 valid fixture controls accepted;
- 0 independent-checker disagreements across all 386 classifications; and
- a zero-production-import checker that independently parses, binds, and
  verifies every artifact and signature;
- byte-identical source/clean-wheel valid decisions; and
- byte-identical source/clean-wheel refusal decisions;
- targeted Ruff checks clean; and
- 459/459 repository tests passed.

The stress corpus SHA-256 is
`0d842d9d6dca34a98f1c50255f86bc6ecf86ae8d81fb1665f85c8509875e99ac`.
The independent audit SHA-256 is
`4dac9dbe9e13d6c861fdcd9c4577a0ca4ceca55b24c883bd44df05a7c52315a0`.
The clean wheel SHA-256 is
`20f394bae603354fc278b0cb3ef7ccf080cde715421d5d960a137a9df3ea75e9`.

## Pre-outcome safety correction

Implementation review found a rival failure mode before generating any
outcome: an owner signature must not erase unrelated unresolved review risks.
The verifier therefore accepts only a review decision whose sole remaining
blocker is `explicit_owner_release_authorization_required`. A decision that
still reports missing reviewer independence or registry-governance controls
is ineligible even when the owner signature is otherwise valid. The original
384-case matrix and stopping rule were unchanged; a separate regression test
covers this stricter condition.

## Installed usage

```bash
agnxiv verify-owner-release-authorization \
  signed-review-decision.json owner-authorization.json owner-public-key.pem \
  --expected-owner-key-id "$PROTECTED_OWNER_KEY_SHA256" \
  --expected-owner-id "$PROTECTED_OWNER_ID" \
  --output owner-release-decision.json
```

The expected key digest and owner identifier must come from protected,
independent configuration. They must not be copied from the untrusted
authorization being checked.

## Significance and competitive boundary

This closes a concrete audit-record gap between an authenticated review and a
release owner's decision. It is useful to release owners, auditors, and
downstream consumers because the authorization is portable and bound to the
exact reviewed bytes. It is not a new cryptographic primitive: verifier-side
trust roots, signed release metadata, expiry, and artifact binding are
established practice in TUF, Sigstore, and SLSA-style supply-chain controls.
The result would be too incremental if it did not prevent a real false-release
path; its bounded value here is the exact fail-closed integration and
adversarial evidence for agnXiv's candidate.

## Claim boundary and remaining blockers

All accepted controls use deterministic fixture identities, approvals, and
keys. They prove format and verifier behavior only. They do not establish a
real independent human review, reviewer competence or independence,
reviewer-registry governance, owner identity, protected owner-key custody,
owner intent, or authorization for PR #50. The repository still has no valid
real-world owner authorization record. No merge, tag, release, deployment,
package publication, or submission is authorized by this result.

Reproduce:

```bash
python scripts/run_v020_owner_release_authorization_stress.py \
  --output results/v020_owner_release_authorization/stress.json.gz
python scripts/check_v020_owner_release_authorization.py \
  results/v020_owner_release_authorization/stress.json.gz \
  --output results/v020_owner_release_authorization/audit.json
pytest -q tests/test_owner_release_authorization.py
```
