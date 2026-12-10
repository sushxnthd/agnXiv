# v0.2.0 independent security-review handoff result

Date: 2026-12-10 UTC

## Result

The prospectively frozen handoff experiment passed.

- Candidate commit: `466f2a93fdfc612799d47d80b8b14e7b56787c69`
- Hosted independent-review artifact: `15819384140`
- Hosted artifact SHA-256:
  `32a92ebdef3f1591c47d8c9ee20b5a26f4314f751382778265b3efc7a57d3bd8`
- Handoff content SHA-256:
  `c349c616f9ca6f087c1c122518b0bce3dd344c961f96671e27b13e36f1cc72c4`
- Persisted handoff file SHA-256:
  `3912d29c2a3e036c45057e507696f6603be845a40904dff3b808d74f818585d4`
- Deterministically compressed raw stress corpus SHA-256:
  `d9e5cc1622a413349360bf7021ab58f6cac07865a933aa26c4be24739a1bb056`
- Independent audit SHA-256:
  `d4ef9c74f69b37ec39eaabe89c87f8e114e265bb481110675b5f622c27d317fc`
- Adversarial receipts: 1,024 across 16 equally sized mutation families
- False passes: 0
- Valid controls: 2 (`approved`, `changes_required`)
- False rejects: 0
- Independent-checker disagreements: 0
- Normal versus `python -O` decision bytes: identical
- Release authorized: false

The attacks substituted candidate, handoff, and bundle bindings; removed,
duplicated, or invented checklist entries; confused reviewer and decision types;
emptied or traversed reviewed-artifact paths; blanked findings; changed schema;
and injected `release_authorized=true`. All were rejected.

## Product consequence

An external reviewer now has a deterministic handoff that binds the exact
candidate and hosted review artifact to the security scope and required attack
classes. A closed-schema receipt can be checked locally, and any accepted
receipt still returns `release_authorized=false` with explicit remaining
publication blockers. This removes an ambiguous, manual handoff step without
letting automation impersonate the owner or the reviewer.

Reproduce with:

```bash
python scripts/build_v020_security_review_handoff.py \
  --candidate 466f2a93fdfc612799d47d80b8b14e7b56787c69 \
  --review-artifact-id 15819384140 \
  --review-bundle-sha256 32a92ebdef3f1591c47d8c9ee20b5a26f4314f751382778265b3efc7a57d3bd8 \
  --output results/v020_security_review_handoff/handoff.json
python scripts/run_v020_security_review_handoff_stress.py \
  results/v020_security_review_handoff/handoff.json \
  --output results/v020_security_review_handoff/stress.json.gz
python scripts/check_v020_security_review_handoff_stress.py \
  results/v020_security_review_handoff/handoff.json \
  results/v020_security_review_handoff/stress.json.gz \
  --output results/v020_security_review_handoff/audit.json
```

## Boundaries

This is not an independent human security review. The receipt is structural;
it does not cryptographically authenticate reviewer identity, independence,
competence, or signature custody. It does not prove absence of vulnerabilities,
authorize PR merge, create a tag, publish a package, or deploy a service. A real
independent reviewer, authenticated review record, and separate explicit owner
release decision remain required.
