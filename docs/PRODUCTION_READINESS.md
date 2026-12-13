# AgnXiv Production Readiness

Production grade means the system remains scientifically conservative and operationally recoverable under failures. A green demo is not enough.

## Public CLI release gate

- [x] The published `v0.1.0` wheel downloads, matches its release SHA-256, installs in a clean virtual environment, and exposes the CLI.
- [x] Local sandbox prerequisites are checked before repository download or scientific execution, with machine-readable remediation.
- [x] One stable CLI command spans pinned public-paper intake, repository/environment resolution, sandboxed execution, evidence bundling, conservative verdict, and JSON audit export.
- [x] Setup failures produce nonzero exit status and a durable audit record without creating a scientific false pass.
- [x] The exact-head clean-runner acceptance workflow completes the pinned real external paper/repository case and preserves its audit artifact.
- [x] The exact-head dependency audit and service-image scan pass with the repaired Python and Debian package floors. See `docs/V020_SERVICE_IMAGE_PAM_ZSTD_RESULT.md`.
- [x] The downloaded v0.2.0 candidate bundle is independently reconstructable: exact file-set/hash binding, wheel/sdist Python parity, pinned external identities, conservative abstention, and a 192-case zero-false-pass mutation matrix pass. See `docs/V020_RELEASE_CANDIDATE_BUNDLE_AUDIT_RESULT.md`.
- [x] The persistent release branch has been reconciled with current `main` without discarding either the candidate-bundle evidence or mainline scientific/security gates. Runtime and project versions now agree at 0.2.0, candidate release notes are present, and the fail-closed release contract passes locally. See `docs/V020_MAINLINE_RECONCILIATION_RESULT.md`.
- [x] The hosted release-candidate artifact is bound to the persistent branch
  head rather than GitHub's synthetic pull-request merge commit. Branch head
  `75922cef568d00ac2e3a1413a3b6a46a1e562123` passed all 17 hosted workflows;
  the candidate bundle and independent review evidence bind that exact commit.
- [x] The actual post-merge mainline path is protected and draft-first: it can
  repair only a same-commit draft, re-downloads and independently verifies the
  closed asset set, and clean-installs the downloaded wheel before publication.
  Primary and zero-import 168-case evaluations each produced zero false passes
  and zero false rejects. See `docs/V020_MAINLINE_DRAFT_FIRST_PUBLICATION_RESULT.md`.
- [x] The newly disclosed fixed HIGH `CVE-2026-85091` is absent from the hosted
  pull-request merge-state image after enforcing
  `zlib1g>=1:1.2.13.dfsg-1+deb12u1`. Service-image run `46359132101` and the
  protected release build in run `46359132032` both installed the fixed
  package and passed the unchanged blocking Trivy gate; all 17 workflows
  associated with branch head `52ac37a` succeeded. This does not establish a
  merge, tag, publication, or deployment. See
  `docs/V020_SERVICE_IMAGE_ZLIB_RESULT.md`.
- [x] The final draft-release asset gate independently reconstructs the downloaded external paper/repository identity, execution integrity, measured evidence, provisional contradiction, and conservative final abstention. A preserved digest-consistent `VERIFIED` mutation that the parent gate accepted is now rejected; the expanded 16,384-case matrix has zero false passes and zero false rejects. See `docs/V020_RELEASE_PUBLICATION_GATE_ADVERSARIAL_RESULT.md`.
- [x] The exact green v0.2.0 candidate has a fail-closed release-freeze packet binding lineage, all 17 hosted workflows, both artifact metadata records, the prior clean-consumer audit, and unresolved review gates. A zero-primary-import checker rejected 32/32 adversarial mutations with zero false passes. Fresh byte-level re-audit remains unavailable after HTTP 503 responses and human review remains pending, so the packet correctly reports `machine_release_ready=false` and `release_authorized=false`. See `docs/V020_RELEASE_FREEZE_RESULT.md`.
- [x] A later exact-byte decision packet closes the candidate's automated gate:
  all 17 workflows, all three unexpired hosted artifacts, 43/43 wheel/sdist
  modules, the pinned external example, an offline `--no-index` install, and
  two independent 192-case stress matrices pass. The independent decision
  checker rejected 38/38 mutations. It reports `machine_release_ready=true`
  but deliberately keeps `release_authorized=false` while human security
  review is pending. See `docs/V020_FINAL_MACHINE_READINESS_RESULT.md`.
- [x] A deterministic independent-review handoff binds the exact candidate,
  hosted review artifact, security scope, attack checklist, and receipt schema.
  Its prospectively frozen 1,024-case adversarial matrix has zero false passes,
  and even an accepted receipt keeps `release_authorized=false`. This closes
  the machine handoff gap only; reviewer identity/signature verification and
  the actual human review remain pending. See
  `docs/V020_INDEPENDENT_SECURITY_REVIEW_HANDOFF_RESULT.md`.
- [x] The review receipt boundary is available from the installed wheel as an
  offline, atomic, overwrite-refusing CLI command. It preserves exact
  classification on the frozen 1,024-case matrix, passes a clean-wheel
  consumer test, and cannot authorize release. See
  `docs/V020_INSTALLED_REVIEW_RECEIPT_GATE_RESULT.md`.
- [x] An external reviewer can prepare the exact closed-schema receipt without
  manually copying candidate, handoff, bundle, or attack-class identifiers.
  The CLI requires explicit independence and complete-checklist confirmations,
  rejects out-of-scope artifacts and blank findings, refuses overwrite, and
  reuses the receipt verifier before atomic export. This is logistics tooling,
  not review evidence or release authority. See
  `docs/V020_REVIEW_RECEIPT_PREPARATION_RESULT.md`.
- [x] The installed wheel can authenticate a signed receipt against an exact,
  independently expected, handoff-bound reviewer registry and Ed25519 key
  while remaining fail-closed. A later coherent-substitution falsification
  corrected the earlier self-anchored 1,024-case claim: the old rule accepted
  64/64 coherent attacks, while the anchored rule accepts 0/128 attacks and
  2/2 controls with independent-checker and clean-wheel agreement. This proves
  anchored key possession only; real commitment governance, reviewer
  independence, the human review, and owner authorization remain pending. See
  `docs/V020_REVIEW_REGISTRY_TRUST_ANCHOR_RESULT.md`.
- [x] The installed wheel has a closed, expiring owner-authorization format
  that separately anchors owner identity and Ed25519 key, binds the exact
  approved review, candidate, registry, tag, and action, and refuses unrelated
  unresolved review blockers. The frozen matrix accepts 0/384 attacks and 2/2
  fixture controls with zero independent-checker disagreements. This closes
  the machine format only; no real owner identity, protected key, intent, or
  authorization has been supplied. See
  `docs/V020_OWNER_RELEASE_AUTHORIZATION_RESULT.md`.
- [x] The signed-review and owner gates are now composable through an explicitly
  authenticated governance-risk transition, and the protected publication job
  executes the complete chain before any tag or draft-release mutation. The old
  non-composable test-fixture shortcut is preserved as a negative regression;
  0/416 attacks passed, 2/2 controls passed, and a zero-production-import checker
  agreed on all 418 rows. This establishes deterministic integration only. No real
  reviewer, governance, owner, protected secrets, or release authorization has been
  supplied. See `docs/V020_RELEASE_AUTHORIZATION_CHAIN_RESULT.md`.
- [x] A subsequent whole-workflow audit found and removed a legacy typed-confirmation
  dispatcher that could mutate the v0.2.0 release without consuming the signed-review,
  governance, or owner decisions. The release contract now rejects known tag/release
  mutation primitives outside `.github/workflows/release.yml`. See
  `docs/V020_LEGACY_PUBLICATION_BYPASS_RESULT.md`.
- [x] The exact current secure head `aa57bc4` now has a fresh byte-level closure:
  all 17 workflows succeeded; all three unexpired hosted artifacts matched their
  GitHub SHA-256 digests; 44/44 wheel and sdist modules matched; the real-paper
  result remained conservatively `UNABLE_TO_VERIFY`; the 192-case bundle matrix
  had zero false passes; and the CPython 3.11 offline wheelhouse retained a
  successful `--no-index` install record. An independent decision checker
  rejected 30/30 closure mutations. Machine readiness is true, but release
  authorization remains false pending real review, governance, and owner
  records. See `docs/V020_EXACT_HEAD_RELEASE_CLOSURE_RESULT.md`.
- [x] The independent-review handoff has been refreshed from its historical
  `466f2a9` binding to exact 17/17-green candidate `69413bb4` and hosted review
  artifact `16657468702`.  GitHub and downloaded artifact digests match; the
  packet binds the exact inner five-file bundle; and the unchanged frozen
  1,024-case receipt matrix has zero false passes, zero false rejects, and zero
  independent-checker disagreements.  This closes packet lineage only; no
  human review or release authorization is claimed.  See
  `docs/V020_CURRENT_HEAD_SECURITY_REVIEW_HANDOFF_RESULT.md`.
- [ ] A reviewed public v0.x tag contains the external-verification CLI, release notes, acceptance evidence, and reproducible artifacts.

The existing `v0.1.0` tag is therefore installable but does not yet satisfy the current stronger definition of shipped end-to-end usability. See `docs/CLI_EXTERNAL_VERIFICATION_RELEASE_GATE.md` and `CHANGELOG.md`.

## P0 launch gates

All P0 items must be true before calling the hosted service production-grade.

### Scientific safety

- [x] Reported numeric values do not influence zero-manifest locator selection.
- [x] Ambiguous locators abstain.
- [x] Non-zero research execution cannot receive a positive numeric verdict.
- [x] Host source and external artifacts are mutation-checked.
- [x] RedBench has a zero-false-pass regression gate.
- [x] Floating/unreconstructed dependency environments are labeled **CONDITIONAL** evidence rather than silently treated as publication-era equivalence.
- [x] Multiple claim bundles from one run are preserved.
- [x] Every auto-planned decisive bundle is cryptographically bound to its exact frozen locator at both verdict and callback boundaries.
- [x] Hosted callbacks bind the requested arXiv identity, exact manuscript digest, every additional bundle, and frozen locator to one matching scientific claim.
- [x] Repeated attempts sharing the same evidence cluster are not counted as independent votes.
- [x] Hosted auto-planned verdicts fail closed unless an Ed25519 authority attestation passes the configured trusted-registry threshold and exact manuscript, repository, claim, metric, and locator binding.
- [x] Multi-party authority thresholds distinguish key count from explicitly configured trust-domain count; issuer aliases, missing domain metadata, and revoked-domain keys cannot satisfy independent quorum.
- [x] Every authority signature binds the exact registry snapshot that supplies public keys, revocation state, trust-domain assignments, and quorum thresholds; substituted registry policy causes abstention.
- [x] Workflow-supplied signed checkpoint history detects same-epoch registry split views across separate gate invocations; history cannot replace the current quorum, and required history fails closed when omitted.
- [x] The authority gate supports an independently supplied monotonic registry-epoch floor; exact but obsolete registry snapshots below that floor cause abstention.
- [ ] A durable external checkpoint advances and serves the trusted minimum registry epoch in production; supporting the gate does not establish that the floor is deployed.
- [x] The gate can authenticate namespace-and-epoch checkpoint objects against a dedicated Ed25519 trust root; deployment and protection of that trust root remain external requirements.
- [x] Quorum checkpoints can bind the exact canonical authority-registry snapshot digest, preventing same-epoch policy forks from reusing a legitimate floor statement.
- [x] A recursively linked final checkpoint commitment binds every disclosed predecessor path; endpoint-preserving intermediate policy substitutions cause abstention.
- [x] Transparency inclusion can require an Ed25519-authenticated root whose log identity, tree size, root digest, and issuance time match the witness and satisfy explicit age and future-skew bounds.
- [x] A fresh signed transparency root must prove RFC 6962-style append-only consistency with an authenticated prior checkpoint; rewritten prefixes, non-advancing trees, missing proofs, and endpoint mismatches fail closed.
- [x] Authenticated cross-client gossip detects equal-size split views and requires valid pairwise consistency proofs for unequal-size views; missing cross-view evidence causes abstention.
- [x] Strict gossip authorization can require distinct authenticated administrative-domain bindings from the trusted observer registry; observer-ID Sybils, canonical domain aliases, and unscoped legacy observers cannot satisfy a two-domain quorum.
- [x] Strict gossip binds the observer/domain quorum to the exact signed checkpoint being evaluated; fresh agreement on an older checkpoint cannot authorize an unseen current fork during a partition.
- [x] Strict gossip can bind the complete trusted observer-key, status, and administrative-domain registry to a protected canonical digest; substituted observer registries fail closed before satisfying a quorum.
- [x] Strict gossip can bind the observer registry to a normalized deployment namespace and monotonic epoch, rejecting stale, cross-namespace, and floorless registry commitments.
- [ ] The expected observer-registry digest is provisioned through protected production configuration with independently governed change control; implementing the comparison does not establish that deployment trust boundary.
- [ ] Independent gossip observers and their protected signing keys are deployed across separate administrative domains; the implemented gate alone does not establish global monitor coverage.
- [ ] A real reviewer registry, independent key custody and revocation, reviewer-selection policy, and multi-party governance are deployed and externally audited; cryptographic registration does not establish scientific correctness.
- [ ] The expected reviewer-registry commitment is provisioned through
  protected configuration with independently governed rollback-resistant
  change control; implementing the comparison does not establish that trust
  boundary.
- [ ] A protected owner identity and Ed25519 key commitment are provisioned
  through governed release configuration, and the real owner signs one exact,
  eligible reviewed candidate. Fixture controls do not satisfy this gate.
- [x] Held-out false-pass validation includes 308 distinct external paper-level negative-control clusters with zero false passes and a one-sided 95% upper bound of 0.9679% (`research/results/external-false-pass-v1-2026-10-19.md`).
- [x] Central-claim routing was validated on 86 disjoint held-out papers from two external metadata sources. Aggregate Recall@3 is 98.84% and Recall@5 is 100% against frozen author-metadata gold (`research/results/centrality-production-v1-2026-10-19.md`).
- [x] Historical environment recovery exceeded its frozen threshold on a fresh disjoint SciCoQA slice: dependency-source classification 30/31 = 96.77% and dependency-only environment construction 7/8 = 87.5% (`research/results/historical-environment-v1-2026-10-19.md`).

### Execution security

- [x] Research execution is separated from the control plane.
- [x] Research containers run non-root with private IPC, without network, added Linux capabilities, or write access to host evidence.
- [x] GitHub credentials are not persisted into research execution.
- [x] Worker callbacks require GitHub Actions OIDC.
- [x] Returned Git commit must match the control-plane pinned commit.
- [x] Dependency installers do not receive the research source tree.
- [x] Hosted research execution has a dedicated outer VM boundary: each execution job runs on a fresh GitHub-hosted VM, while untrusted code runs in a no-network, non-root, read-only Docker sandbox. The execution job is regression-tested to have no OIDC token access or AgnXiv service credentials (`.github/workflows/sandbox-boundary.yml`).
- [x] Continuous Python dependency vulnerability scanning with a blocking `pip-audit` gate and CycloneDX SBOM output.
- [x] Static security analysis gates cover Python source with Bandit and GitHub Actions with zizmor.
- [x] Container/OS package vulnerability scanning blocks HIGH/CRITICAL findings in the hosted service image.
- [x] Threat-model review and external automated security analysis are release gates: Bandit, zizmor, Trivy, pip-audit/SBOM, and GitHub CodeQL security-extended queries (`docs/SECURITY_REVIEW.md`).
- [ ] Independent human penetration/security review before accepting private artifacts or expanding beyond the public-beta risk envelope.

### Control-plane reliability

- [x] PostgreSQL is required for production readiness.
- [x] High-entropy API keys are required for readiness.
- [x] HTTPS public URL and HTTPS OIDC audience are required.
- [x] Signing key must be configured and cryptographically parseable.
- [x] Stale jobs are failed automatically so lost callbacks cannot permanently consume quota.
- [x] Active-job and hourly quotas exist.
- [x] Liveness and strict readiness endpoints exist.
- [x] Capability metadata endpoint exposes the supported API contract without secrets.
- [x] Idempotency keys for job creation, with database uniqueness and conflicting-request rejection.
- [x] Authenticated operator job metrics and request correlation IDs.
- [x] Authenticated operational SLO evaluation (`/v1/ops/status`) checks database reachability, transparency-chain integrity, active-job age/capacity, and stale-callback error budget; `.github/workflows/ops-slo-monitor.yml` runs the contract in CI and can poll production every 15 minutes when `AGNXIV_PRODUCTION_URL` and `AGNXIV_MONITOR_API_KEY` are configured.
- [x] Backup/restore drill for PostgreSQL runs in CI and weekly, verifies restored job data and transparency-chain integrity, and confirms append-only database guards survive restoration.
- [x] Key rotation procedure and issuer-key rollover metadata, including active/retired/revoked Ed25519 key discovery and fail-closed keyring validation (see `docs/KEY_ROTATION.md`).
- [x] Multi-region recovery strategy is documented and an independent-instance failover drill runs in CI/weekly: region A is backed up, restored into an independent region B PostgreSQL server, region A is stopped, and region B must retain all jobs plus a valid transparency chain (`docs/DISASTER_RECOVERY.md`, `.github/workflows/cross-region-recovery-drill.yml`).

### Evidence durability

- [x] Git commit, manuscript, artifacts, runtime identity, output digests, and locator are recorded.
- [x] Verification statements can be signed with DSSE/Ed25519.
- [x] Living Attempt → Record → Challenge model exists.
- [x] Independence-aware claim aggregation exists with regression coverage.
- [x] Append-only database-backed transparency log independent of GitHub issue availability, with deterministic result commitments, hash chaining, public read endpoints, and database mutation guards.
- [x] Completed verification evidence is archived transactionally in an append-only, content-addressed PostgreSQL evidence capsule with a minimum ten-year retention deadline, public commitment endpoint, authenticated full-capsule retrieval, and digest-preserving backup/restore plus cross-region failover tests (`docs/EVIDENCE_RETENTION.md`).
- [x] DOI/publication identity can be bound before execution through exact-match Crossref resolution with DataCite fallback; the normalized DOI, registry metadata, and SHA-256 of the canonical registry record are injected into each verification bundle before in-toto/DSSE signing and retained in the durable evidence capsule (`docs/PUBLICATION_REGISTRY.md`).

## Evidence grades

Raw verifier verdicts and scientific evidence strength are deliberately separate.

**STRONG** means a decided numeric result used an explicit locator, clean execution, immutable evidence, and a base-only/locked/version/hash-pinned dependency environment.

**CONDITIONAL** means the numeric comparison executed cleanly with an explicit locator, but the reconstructed dependency environment is not strong enough to claim publication-era equivalence.

**INCONCLUSIVE** covers missing execution integrity, ambiguous/fallback observation semantics, or no decided numeric verdict.

A CONDITIONAL CONTRADICTED result is therefore a measured divergence in the executed reconstructed environment, not a strong paper-level falsification claim.

## Release rule

Do not replace a failed P0 safety gate with a looser threshold merely to improve verification coverage. Production coverage is subordinate to selective correctness.


## Current-head artifact byte audit (2026-12-03)

Target head `5f05da77681dd14c26879d792360454148a0f551` now has a completed
exact-byte consumer audit:

- candidate artifact `15698539945`, SHA-256
  `d3ba722832f5fe31352cc62b3213c674c183fafacec58776b2ae651c0750955f`;
- review artifact `15698203547`, SHA-256
  `1a78542c4087bb7dc12040296406a9425e632e0749fb42baba5c01f98bc503c0`;
- 43/43 wheel/sdist Python modules byte-identical;
- 192 attacks, zero false passes; 32/32 valid controls;
- both ambiguous real-paper observations remain `UNABLE_TO_VERIFY`;
- normal and optimized auditor outputs byte-identical.

The first generic-auditor attempt is preserved as an implementation failure:
it required an impossible manifest self-digest.  The corrected contract has a
dedicated regression.

The target hosted job clean-installed the wheel successfully.  A separate
restricted consumer install remains incomplete because this runner had no
offline `pydantic` or `typer` wheels.  Do not relabel that missing
dependency-complete replay as a pass.

This audit removes the artifact-transport uncertainty for the stated target
head.  It does not authorize a merge, tag, publication, release, or
deployment.  Independent human review remains required.
