# Changelog

All notable user-facing changes are recorded here. AgnXiv follows semantic
versioning; entries under **Unreleased** are release-candidate changes and are
not claims about the existing public artifact.

## Unreleased

### Security

- Removed the obsolete `publish-v0.2.0` workflow, whose typed confirmation and
  branch-head check could bypass the signed-review, governance, and owner gates
  enforced by the protected mainline release workflow. The release contract now
  rejects known tag or release mutation primitives in every workflow other than
  `.github/workflows/release.yml`.

- The digest-pinned service image now upgrades and fail-closed version-checks
  `zlib1g>=1:1.2.13.dfsg-1+deb12u1`, preserving the blocking Trivy policy for
  the fixed HIGH `CVE-2026-85091` reported by exact-head service-image and
  release workflows.

- The service image now upgrades and fail-closed version-checks all four
  Linux-PAM binary packages and `libzstd1`, preserving the blocking Trivy
  policy while repairing the five fixed HIGH findings observed in service-image
  run 46180751259. Exact-head run 46212499292 passed with zero findings and
  completed both health and fail-closed readiness smoke tests.

### Release verification

- The installed CLI now exposes `agnxiv prepare-review-receipt`, which derives
  exact candidate, handoff, review-bundle, and required-attack-class bindings
  from a review handoff. It requires explicit independence and checklist
  confirmations, accepts only handoff-scoped reviewed artifacts, refuses blank
  findings and overwrite, and validates the closed receipt before atomic
  export. The unsigned output records reviewer assertions but cannot
  authenticate them or authorize release.

- The current secure v0.2.0 head now has an exact-byte release closure after
  the authorization-chain and legacy-bypass repairs: 17/17 hosted workflows,
  three downloaded artifact digests, 44/44 wheel/sdist modules, a conservative
  real-paper abstention, 0/192 bundle attack false passes, and the frozen
  offline install record all agree. The machine gate is closed; real human
  review, governance authorization, and owner authorization remain mandatory.

- The installed CLI now exposes
  `agnxiv verify-owner-release-authorization`, which verifies a separately
  anchored, expiring Ed25519 owner signature over the exact approved review,
  candidate, reviewer-registry digest, v0.2.0 tag, and release action. The
  frozen gate accepts 0/384 attacks and 2/2 fixture controls with zero
  independent-checker disagreements. It refuses decisions with unrelated
  unresolved review blockers; fixture acceptance is not real release
  authorization.

- The signed-review gate now requires an independently supplied protected
  reviewer-registry commitment. A prospectively frozen falsification found
  that the previous self-anchored rule accepted 64/64 coherent registry
  substitutions and rollbacks; the repaired gate accepts 0/128 attacks and
  2/2 controls with independent-checker and clean-wheel agreement. This is a
  bounded product-safety repair, not a claim of cryptographic novelty or real
  reviewer independence.

- The installed CLI now exposes `agnxiv verify-signed-review-receipt`, which
  authenticates an exact receipt against an independently expected,
  handoff-bound reviewer registry and Ed25519 key. The earlier frozen
  1,024-case mutation matrix had zero false passes but omitted coherent
  registry replacement; its bounded result is preserved and explicitly
  corrected. The command proves anchored key possession, not real-world
  independence or release authority.

- The installed CLI now exposes `agnxiv verify-review-receipt`, allowing an
  external reviewer to validate the exact candidate/handoff/bundle/checklist
  bindings and atomically export a fail-closed decision without Docker,
  network access, or a source checkout. The frozen 1,024-case matrix retains
  zero false passes, and accepted receipts cannot authorize publication.

- The exact v0.2.0 candidate now has a reproducible final machine-readiness
  packet binding all 17 successful workflows, three downloaded hosted
  artifacts, exact package bytes, and a closed offline wheelhouse. Independent
  mutation audits have zero false passes. The machine gate is closed, but
  release authorization remains false pending independent human security
  review and an explicit owner publication decision.

- The real post-merge release path is now protected, draft-first, recoverable,
  and fail-closed. It re-downloads the closed GitHub release-asset set,
  verifies metadata, checksums, manifest identity and release gates, then
  clean-installs the downloaded wheel before making the release public. Two
  independent 168-case evaluations reject all 160 adversarial states and
  accept all 8 controls.

- The release-candidate workflow now selects the persistent PR head rather
  than GitHub's synthetic merge commit, checks out that exact identity, and
  fails closed if the checkout, manifest, parity report, or reviewer bundle
  diverges. The triggering green-but-unpublishable artifact is retained as a
  negative result.
- The downloaded v0.2.0 candidate is now independently reconstructable from a
  deterministic five-file review bundle. Primary and zero-import checks bind
  the exact commit, manifest hashes, wheel/sdist Python sources, pinned external
  paper and repository, execution integrity, and conservative verdict. A
  prospectively frozen matrix rejects 192/192 mutations with zero false passes
  while accepting 32/32 valid archive-layout controls.

## [0.2.0] - release candidate

Candidate label: **0.2.0 - release candidate**.

This section describes the candidate artifacts on the research branch. It is
not a claim that v0.2.0 has been tagged or published.

### Added

- `agnxiv doctor` reports Git, PDF, Docker CLI, and Docker daemon readiness
  with machine-readable remediation.
- `agnxiv verify-external` provides one stable command for a pinned public
  arXiv manuscript and GitHub repository, from intake through sandboxed
  measurement and an exportable JSON audit record.
- `agnxiv verify-review-receipt` exposes the independent-review handoff gate
  through the installed wheel while retaining explicit owner authorization.
- `agnxiv verify-signed-review-receipt` adds registry-bound Ed25519
  authentication and requires a verifier-side expected registry commitment,
  while preserving external reviewer-governance and owner-authorization
  blockers.
- `agnxiv verify-owner-release-authorization` adds an atomic, overwrite-
  refusing owner-decision export with independent key/identity trust anchors,
  exact review binding, and expiry. No fixture key authorizes publication.
- Setup failures are exported before repository download or scientific
  execution, while conservative scientific abstentions remain successful
  completed workflows.
- A clean-runner GitHub acceptance workflow exercises the CLI against the
  pinned metacognitive-monitoring battery example and preserves its audit
  artifact.
- The manual v0.2.0 publication path now uses a checked-in fail-closed policy
  before draft creation and before publication. Exhaustive adversarial matrices
  reject all 61 unsafe preflight states and all 1,023 mutated post-draft states
  with zero false passes, while an independent audit verifies workflow order.

### Security

- The frozen service environment requires `opentelemetry-api==1.45.2` and
  `pypdf==6.21.4`, closing the eight vulnerabilities reported by the
  exact-head dependency audit.
- The digest-pinned service image upgrades and version-checks `apt` and
  `libapt-pkg6.0` at build time, in addition to the existing OpenSSL checks.

### Known release blockers

- The exact-head release-candidate workflow has built, clean-installed, and
  exercised the wheel against the pinned external-paper example.
- PR #50 remains draft and unmerged; no automatic merge is authorized.
- Public release requires independent review plus governance and owner
  authorization. After an authorized merge, the sole publication workflow runs
  behind the protected release environment, creates or repairs a draft,
  re-downloads and hash-checks every asset, clean-installs the downloaded wheel,
  and only then publishes the release.
- Docker remains an explicit prerequisite for local sandboxed execution.

## 0.1.0 - 2026-10-19

- First public Python wheel and source release.
- Declarative claim verification, evidence fingerprinting, Docker isolation,
  explicit observation locators, in-toto statements, and optional DSSE
  signing.
- Public release artifact installation is verified, but the stronger
  end-to-end external-paper acceptance gate was not part of this tag.
- Signed issuer-key rollover metadata, an append-only transparency ledger, and
  content-addressed evidence capsules.
- Crossref/DataCite publication identity binding.
- Ephemeral hosted-worker boundary attestation, security scanning, operational
  SLOs, PostgreSQL recovery drills, and cross-region failover validation.
- Frozen scientific validation gates for false-pass control, central-claim
  routing, and historical environment recovery.
- Reproducible release builds, checksums, SBOM, provenance attestation, and
  release-contract automation.
