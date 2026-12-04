# v0.2.0 release-freeze result

Date: 2026-12-03 UTC

## Bounded result

The release-freeze verifier accepts the structure of frozen candidate
`32fe60505d58d28cd1a86e650b909833547c309d`, but returns
`machine_release_ready: false` and `release_authorized: false`.

Two blockers are preserved rather than inferred away:

1. the exact current candidate and independent-review artifacts could not be
   re-downloaded for a fresh byte-level audit; three attempts for each artifact
   returned HTTP 503; and
2. independent human review remains pending.

This is a release-preparation artifact, not a release approval. No tag was
created, no draft was merged, and no deployment is claimed.

## Frozen evidence

- Implementation-audited head: `e745c7d4014dbe3af919d9796b9ebc6f368505bc`
- Frozen candidate head: `32fe60505d58d28cd1a86e650b909833547c309d`
- Protocol commit: `792261088f5cf98104d6e74bc36b518b340c1ddb`
- Compare closure: four commits ahead, zero behind, merge base equal to the
  implementation-audited head, and exactly four changed evidence/ledger files
- Runtime/package/workflow changes after the implementation audit: zero
- Hosted workflow closure at the frozen candidate: 17/17 completed successfully
- Bound hosted artifacts: two, with exact artifact IDs and GitHub digests
- Public `v0.2.0` tag at freeze time: absent
- Prior external-consumer audit: passed at the implementation head, 43/43
  wheel/sdist Python modules equal, 0/192 stress false passes, 32/32 controls,
  and both real-paper workflows conservatively `UNABLE_TO_VERIFY`

## Independent falsification

The independent checker shares no imports with the primary verifier and
reconstructs the decision from the frozen input. It rejected all 32 mutations:

- lineage, merge-base, changed-file, and commit-count corruption;
- PR state, draft state, mergeability, merge, and tag corruption;
- missing, duplicated, pending, failed, or wrong-head workflows;
- missing, duplicated, expired, wrong-ID, wrong-digest, or wrong-head artifacts;
- corruption of the prior audit, including a false-pass mutation; and
- unsupported claims that byte audit or human review passed.

Observed: 32 attacks, zero false passes, one valid blocked control, and one
synthetic fully evidenced ready control. Even the ready control returns
`release_authorized: false`; publication remains an explicit human action.

An implementation audit caught and repaired an initial use of Python `assert`
inside the independent checker. Because `python -O` removes assertions, that
form was not retained as release evidence. The durable checker uses explicit
exceptions; normal and optimized execution now produce byte-identical audit
JSON, and a regression test rejects any reintroduced `ast.Assert` node.

## Reproduction

```bash
python scripts/verify_v020_release_freeze.py \
  results/v020_release_freeze/input.json \
  --output results/v020_release_freeze/decision.json
python scripts/audit_v020_release_freeze.py \
  results/v020_release_freeze/input.json \
  results/v020_release_freeze/decision.json \
  --output results/v020_release_freeze/audit.json
python -m pytest tests/test_v020_release_freeze.py
```

Expected decision blockers:

- `current_head_independent_byte_audit_unavailable`
- `independent_human_review_pending`

## Product consequence

A reviewer now has one machine-checkable packet that binds the candidate
lineage, the full hosted workflow set, artifact metadata, prior consumer audit,
and the unresolved gates. Hosted success metadata alone cannot produce a
release-ready or release-authorized verdict.

## Limitations

- Artifact IDs and digests are metadata bindings, not substitutes for examining
  the exact downloaded bytes.
- The prior clean consumer audit covers the implementation head. The compare
  closure proves that the later four commits do not touch runtime, packaging,
  or workflow files; it does not turn unavailable current artifact bytes into
  audited bytes.
- The synthetic ready control only tests decision logic. It is not evidence that
  the real candidate passed the missing gates.
- External review, tag creation, publication, deployment, adoption, and
  production-readiness are not claimed.
