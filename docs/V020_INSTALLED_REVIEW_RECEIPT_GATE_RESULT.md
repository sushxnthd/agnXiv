# Installed independent-review receipt gate result

Date: 2026-12-10 UTC

Status: **passed within the frozen product and threat-model scope**.

## Product consequence

The v0.2.0 wheel now exposes the repository's exact fail-closed review receipt
contract as a stable offline command:

```bash
agnxiv verify-review-receipt HANDOFF RECEIPT --output DECISION
```

An external reviewer no longer needs a source checkout or repository script to
validate candidate, handoff, review-bundle, checklist, artifact, independence,
and decision bindings. The command writes atomically, refuses overwrite,
returns nonzero on rejection, requires no Docker/network/optional dependency at
runtime, and always retains `release_authorized=false`.

## Frozen evaluation

- 1,024 adversarial receipts across 16 mutation families: 0 false passes.
- Two valid controls: 0 false rejects.
- Zero-primary-import checker disagreements: 0.
- Prior and packaged verifier classification/output parity: exact.
- Normal and optimized Python decision bytes: identical.
- Accepted, authorization-injection, malformed-JSON, atomic-write, and
  overwrite-refusal CLI tests passed.
- A clean virtual environment installed the built wheel and produced output
  byte-identical to the source-tree CLI.
- Full source stress corpus SHA-256:
  `d9e5cc1622a413349360bf7021ab58f6cac07865a933aa26c4be24739a1bb056`.
- Independent audit SHA-256:
  `d4ef9c74f69b37ec39eaabe89c87f8e114e265bb481110675b5f622c27d317fc`.
- Test wheel SHA-256:
  `3f74bfd7df46678876e2e8e462752319ba778792fc2fa45288b18e97f5c69e48`.
- Accepted decision SHA-256:
  `8a6e376cd85d9809210df3f0259fd1024af0f6d90aa7f8f026b69c7f5a304ab8`.

The first clean-install attempt deliberately used an offline resolver. It
failed before installation because the runner's local cache lacked complete
dependency metadata. That negative result was not relabelled as product
failure or success. Ordinary dependency resolution then installed 13 packages
into a fresh environment; the installed verifier itself ran without network.

## Boundaries

This closes an installability and reviewer-handoff gap. It is not an
independent human review, does not authenticate reviewer identity, competence,
independence, or signature custody, and does not prove absence of
vulnerabilities. It cannot authorize PR merge, tagging, publication, or
deployment. PR #50 remains draft and unmerged; v0.2.0 remains unpublished.
