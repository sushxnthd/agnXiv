# v0.2.0 current-head security-review handoff refresh

Date: 2026-12-13 UTC

Candidate reviewed by the machine gates:
`69413bb4127d4518b69de9ba652c43c3f2191c68`

Status: **fresh reviewer packet available; human review and release
authorization remain pending**.

## Why this refresh was necessary

The previously persisted handoff bound candidate
`466f2a93fdfc612799d47d80b8b14e7b56787c69`.  It could not authenticate a
review of the current 17/17-green candidate.  Reusing it would have left a
lineage gap even though the newer candidate artifacts were independently
machine-checked.

This run applied the already frozen
`V020_INDEPENDENT_SECURITY_REVIEW_HANDOFF_PROTOCOL.md` to the unseen current
candidate.  No receipt rule or attack family was changed after observing the
result.

## Bound artifact

GitHub artifact `16657468702`, `agnxiv-v0.2.0-independent-review`, was emitted
by successful release-candidate workflow run `49070882741`.

- GitHub artifact SHA-256:
  `492e3d4cac39862f2f4b12b91de8e4bf7e5960b56694c362ceaae3a7f50c9025`
- Downloaded artifact SHA-256:
  `492e3d4cac39862f2f4b12b91de8e4bf7e5960b56694c362ceaae3a7f50c9025`
- Inner five-file review bundle SHA-256:
  `f9003654a5c3a88125a6b1c6e2ba9648fad973e92e87a3fef6b344a26b6dcddb`
- Final scientific verdict: `UNABLE_TO_VERIFY`
- Wheel/sdist Python parity: 44/44 modules
- Candidate-bundle attacks: 192 with zero false passes and 32 valid controls

The refreshed handoff has canonical content digest
`4f56a077a5c000ad1cbc009d49a27cda98b4838b491ba0d1590f58b487ca4575`.
Its file SHA-256 is
`cfe2ca50355f9d93adbb1e7c3f53306922205057e857dc13e98eb9644b6def5f`.

## Receipt-boundary falsification

The frozen 1,024-case receipt matrix covered 16 mutation families with 64
cases each.  It produced:

```text
false passes = 0 / 1024
false rejects = 0 / 2 controls
independent-checker disagreements = 0 / 1026
normal versus python -O output = byte-identical
release_authorized = false
```

Durable SHA-256 values:

- stress corpus:
  `2c8d9c2b18b43bc943eb4134c254818c0fbfc1c546267bfdd790fa02595c475f`
- independent audit:
  `d4ef9c74f69b37ec39eaabe89c87f8e114e265bb481110675b5f622c27d317fc`

## Consequence and boundary

An external reviewer can now bind a receipt to the exact candidate and exact
review artifact currently under consideration rather than to a historical
packet.  This closes a reviewer-logistics integrity gap.

It does **not** perform or simulate the human security review, authenticate a
real reviewer, establish reviewer independence or competence, approve a
merge, authorize a tag, or release the package.  Real reviewer, governance,
and owner decisions remain explicit blockers.  The later evidence commit that
persists this result is tooling lineage; it is not silently relabelled as the
reviewed candidate.

## Reproduction

```bash
python scripts/build_v020_security_review_handoff.py \
  --candidate 69413bb4127d4518b69de9ba652c43c3f2191c68 \
  --review-artifact-id 16657468702 \
  --review-bundle-sha256 f9003654a5c3a88125a6b1c6e2ba9648fad973e92e87a3fef6b344a26b6dcddb \
  --output results/v020_current_head_security_review_handoff/handoff.json
PYTHONPATH=src python scripts/run_v020_security_review_handoff_stress.py \
  results/v020_current_head_security_review_handoff/handoff.json \
  --output results/v020_current_head_security_review_handoff/stress.json.gz
python scripts/check_v020_security_review_handoff_stress.py \
  results/v020_current_head_security_review_handoff/handoff.json \
  results/v020_current_head_security_review_handoff/stress.json.gz \
  --output results/v020_current_head_security_review_handoff/audit.json
```
