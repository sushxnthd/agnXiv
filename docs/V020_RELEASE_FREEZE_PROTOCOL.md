# Frozen protocol: v0.2.0 release-freeze certificate

Date: 2026-12-03 UTC

Persistent branch:
`hardening/scoped-environment-recovery`

Draft PR: #50

Implementation candidate previously audited by a clean consumer:
`e745c7d4014dbe3af919d9796b9ebc6f368505bc`

Current evidence/ledger head:
`32fe60505d58d28cd1a86e650b909833547c309d`

## Question

Can the current branch be frozen into an independently inspectable release
decision packet without treating hosted success or artifact metadata as an
independent byte audit, and without authorizing a tag or publication?

## Frozen acceptance conditions

The release-freeze verifier must require all of the following:

1. PR #50 is open, draft, unmerged, and mergeable.
2. The current head is exactly `32fe605...` and is exactly four commits ahead
   of the clean-consumer-audited implementation head with that commit as its
   merge base.
3. The complete changed-file set is exactly:
   - `RESEARCH_ACTIVITY.md`;
   - `docs/V020_FINAL_HEAD_EXTERNAL_CONSUMER_AUDIT.md`;
   - `results/v020_final_head_external_consumer/audit.json`; and
   - `scripts/audit_v020_final_head_external_consumer.py`.
4. No runtime package, packaging contract, dependency lock, workflow, release
   notes, or external-example identity changed after the audited implementation
   head.
5. Exactly the expected 17 workflow names are present at the evidence head,
   all completed successfully, with no missing, duplicate, or foreign-head run.
6. The release-candidate and independent-review artifact metadata bind the
   evidence head, exact artifact IDs and GitHub SHA-256 digests, and unexpired
   state.
7. The prior clean-consumer result remains bound by SHA-256 and records
   `published_release=false`, conservative `UNABLE_TO_VERIFY`, 43/43 Python
   module parity, and 0/192 false passes.
8. Ref `v0.2.0` is absent and no release/publication is claimed.
9. A current-head independent artifact-byte download and audit is a separate
   required field.  Missing bytes or an HTTP 503 must force
   `release_authorized=false`; hosted review metadata cannot substitute for it.

## Adversarial checks

The primary verifier and a zero-primary-import audit must independently reject
mutations to:

- candidate or evidence commit identity;
- compare ancestry/counts or changed-file closure;
- PR state;
- workflow name, status, conclusion, head, or multiplicity;
- artifact name, ID, digest, expiry, or head binding;
- prior consumer-audit hash and conservative outcome;
- tag absence; and
- current byte-audit status or digest requirements.

At least one valid blocked control and one valid fully-audited synthetic control
must be accepted.  The real frozen case is predicted to be structurally valid
but not release-authorized because the current artifact download returned HTTP
503.

## Decision rule

- **Structurally valid, blocked:** all metadata/runtime-continuity checks pass,
  but the independent current-head byte audit is unavailable or failed.
- **Release-ready certificate:** every check passes and a current-head
  independent byte audit is present and digest-bound.  This still does not
  merge, tag, or publish.
- **Falsified:** any structural mutation or false-ready case is accepted.

## Boundaries

The certificate proves only the recorded repository/workflow/artifact decision
state.  GitHub artifact metadata is not the artifact bytes.  Administrative
independence, reviewer competence, environment protection, key custody,
availability, adoption, and deployment remain outside this result.  No merge,
tag, release, or publication is authorized by this protocol.
