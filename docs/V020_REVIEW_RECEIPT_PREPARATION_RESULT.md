# Exact review-receipt preparation result

Date: 2026-12-13 UTC

Status: **passed for the bounded local implementation scope; hosted reproduction pending**.

## Product consequence

The v0.2.0 CLI now prepares an exact unsigned independent-review receipt from a
handoff:

```bash
agnxiv prepare-review-receipt HANDOFF \
  --reviewer "External Reviewer" \
  --decision approved \
  --findings-file findings.txt \
  --reviewed-artifact SECURITY.md \
  --reviewed-artifact docs/SECURITY_REVIEW.md \
  --confirm-independent \
  --confirm-all-required-attack-classes \
  --output receipt.json
```

Candidate commit, handoff digest, review-bundle digest, and the complete
required-attack-class set are derived from the handoff rather than transcribed
by the reviewer. The command accepts only artifact paths in the handoff scope,
requires a non-empty findings file and both explicit confirmations, validates
the final receipt with the same production verifier used by the acceptance
gate, writes atomically, and refuses to overwrite an existing record.

## Checks performed

- The eight focused receipt CLI tests pass.
- A prepared control receipt round-trips through
  `agnxiv verify-review-receipt` and yields `release_authorized=false`.
- Omission of the independence confirmation fails without writing output.
- An out-of-scope `../outside.txt` artifact fails without a partial temporary
  file.
- Existing output is preserved byte-for-byte on overwrite refusal.
- Targeted Ruff checks pass.
- The repository suite collected 486 tests. 485 passed locally. The sole
  failure occurred before the artifact-parity assertion because the reused
  test environment lacks the optional test-time `build` module; it is retained
  as an environment limitation pending hosted reproduction.

## Security boundary

The prepared receipt is unsigned. The flags record assertions made by the
operator; they do not prove real-world reviewer identity, independence,
competence, attack coverage, or correctness of findings. Preparation does not
verify a signature, establish reviewer-registry governance, express owner
intent, merge PR #50, create a tag, publish a release, or deploy anything. The
receipt contains no `release_authorized` field, and the downstream structural
decision remains false for release authorization.

## Remaining decisive gate

Hosted CI must reproduce the full suite on the persistent branch. After that,
an actual independent reviewer must examine the bound artifacts, preserve the
findings, authenticate the exact receipt through the separately anchored
signed-review flow, and leave governance and owner authorization to their
separate protected actors.
