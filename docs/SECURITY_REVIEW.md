# Security review record

## Scope

This review covers the hosted control plane, GitHub Actions execution path,
dependency builder, Docker research sandbox, worker callback identity, artifact
mounts, transparency ledger, and recovery workflows.

## Trust boundaries

1. Public paper/repository inputs are untrusted.
2. Dependency installation is untrusted and receives dependency metadata only.
3. Research execution occurs inside a locked-down Docker container.
4. The container itself runs inside a fresh GitHub-hosted VM execution job.
5. The execution job has no OIDC permission and receives no AgnXiv service
   secrets.
6. The callback runs as a separate job and obtains short-lived GitHub OIDC only
   after the execution artifact exists.
7. The control plane accepts callback results only from the configured workflow
   identity and validates the pinned Git commit and verdict/provenance contract.

## Reviewed attack classes

- path traversal and symlink escape;
- malicious dependency manifests and source-install side effects;
- command injection through repository metadata;
- container privilege escalation and host mutation;
- outbound exfiltration from research execution;
- credential theft from execution workers;
- callback forgery/replay;
- stale worker quota exhaustion;
- API idempotency races;
- signing-key misuse and rollover;
- transparency-log mutation;
- backup/restore integrity loss;
- workflow supply-chain drift.

## Automated review gates

The release branch is continuously checked by:

- Bandit high-severity Python static analysis;
- zizmor GitHub Actions security analysis;
- pip-audit on the frozen service dependency set;
- CycloneDX SBOM generation;
- Trivy HIGH/CRITICAL service-image scanning;
- GitHub CodeQL with the `security-extended` Python query suite;
- immutable SHA enforcement for every GitHub Action;
- sandbox-boundary regression tests on a GitHub-hosted runner.

## Residual risk

No automated scanner can establish absence of sandbox escapes or application
logic vulnerabilities. A real independent penetration test / human security
review remains a deployment requirement before accepting private artifacts or
raising the public-beta risk envelope. That requirement must not be represented
as completed by this repository's own automated review.

## Independent-review handoff

The v0.2.0 candidate now has a deterministic, exact-commit-bound review handoff
and a fail-closed receipt checker. The checker rejects candidate, artifact,
scope, checklist, and authorization substitutions; an accepted receipt still
cannot authorize release. The handoff is logistics and integrity tooling, not
evidence that an independent reviewer has examined or approved the system. See
`docs/V020_INDEPENDENT_SECURITY_REVIEW_HANDOFF_RESULT.md`.

The historical packet was subsequently found to bind an older candidate.  The
same prospectively frozen contract has therefore been replayed against current
17/17-green candidate `69413bb4` and hosted review artifact `16657468702`.
The downloaded artifact matched GitHub's digest, and the refreshed packet
rejected all 1,024 frozen receipt mutations with zero independent-checker
disagreements.  This repairs reviewer logistics only; the human review is
still pending.  See
`docs/V020_CURRENT_HEAD_SECURITY_REVIEW_HANDOFF_RESULT.md`.

The same closed receipt contract is now exposed by the installable CLI through
`agnxiv verify-review-receipt`. The installed-wheel gate reproduces all 1,024
adversarial classifications and both controls exactly, writes decisions
atomically, refuses overwrite, and retains `release_authorized=false`. This
improves reviewer usability; it does not constitute or authenticate the review.
See `docs/V020_INSTALLED_REVIEW_RECEIPT_GATE_RESULT.md`.

The companion `agnxiv prepare-review-receipt` command removes manual copying of
candidate, handoff, bundle, and attack-class identifiers. It requires explicit
human assertions of independence and full checklist coverage, restricts
reviewed-artifact names to the handoff scope, validates the completed closed
schema, and writes atomically without overwrite. The unsigned receipt is still
only a claim by the named reviewer: it does not authenticate identity,
independence, competence, findings, or owner authorization. See
`docs/V020_REVIEW_RECEIPT_PREPARATION_RESULT.md`.

The optional `agnxiv verify-signed-review-receipt` command now authenticates
the exact receipt body against an independently expected, closed,
content-addressed reviewer registry and an active Ed25519 key. A 2026-12-11
falsification showed that the prior self-anchored rule accepted 64/64 coherent
registry substitutions and rollbacks despite the earlier mutation matrix's
bounded zero-false-pass result. The repaired gate accepts 0/128 prospectively
frozen attacks and 2/2 controls. This proves only anchored possession of a
registry-listed key. It does not establish protected commitment governance,
who controls the key, reviewer competence or independence, review correctness,
or publication authority. See
`docs/V020_REVIEW_REGISTRY_TRUST_ANCHOR_RESULT.md`.

The optional `agnxiv verify-owner-release-authorization` command adds the
separate owner-decision layer. It requires protected expected owner identity
and raw-key digest inputs, binds the exact approved review, candidate,
registry, tag, and action, enforces an expiring UTC window, writes atomically,
and refuses any review that retains non-owner publication blockers. Its frozen
384-attack matrix has zero false passes and the zero-production-import checker
has zero classification disagreements. This validates a format and verifier,
not the fixture identities or keys; PR #50 still has no real independent
review or owner release authorization. See
`docs/V020_OWNER_RELEASE_AUTHORIZATION_RESULT.md`.
