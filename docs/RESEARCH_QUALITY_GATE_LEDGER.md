# Research quality gate ledger

This ledger records the current significance, competitive, and evidence gates
for agnXiv's single active v0.2.0 validation/production kernel. It is cumulative;
the status changes only when durable evidence changes the assessment.

## 2026-12-13 — exact review-receipt preparation

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (release-facing usability) | `agnxiv prepare-review-receipt` derives every machine binding from the handoff, requires explicit human confirmations, restricts artifact names to the review scope, validates the closed schema, and atomically refuses overwrite. See `docs/V020_REVIEW_RECEIPT_PREPARATION_RESULT.md`. | A real reviewer no longer has to hand-author security-sensitive digests and checklist fields. This removes a concrete onboarding error path, not the external-review blocker. |
| Competitive | PASS for bounded reviewer logistics; UNKNOWN externally | The command follows fail-closed CLI practice and reuses the verifier as the only schema authority. It neither invents a novel review method nor treats self-assertion as authentication. | Have an actual independent reviewer use the command, then authenticate the exact output through the separately anchored signed-receipt path. |
| Evidence | PASS for local implementation scope; FAIL/UNKNOWN for real review | Eight focused CLI tests pass, including round-trip verification, confirmation refusal, traversal refusal, and overwrite refusal; Ruff is clean. Of 486 repository tests, 485 pass locally; the sole unexecuted parity case is blocked because the reused environment lacks the `build` module. `release_authorized` remains absent from the receipt and false in the verified decision. | Hosted gates must reproduce the full suite. Real reviewer identity, independence, findings, governance, and owner authorization remain unsatisfied. |

### Strongest counterexamples and rival explanations

- A command that merely filled JSON could silently create a malformed or
  overbroad receipt. The implementation calls the production verifier before
  export, and an out-of-scope traversal path is rejected without creating a
  partial file.
- Checkboxes could be mistaken for proof. The output is deliberately unsigned;
  documentation states that confirmations are reviewer assertions, not
  authenticated facts.
- A valid prepared receipt still cannot authorize publication. Round-trip
  verification returns `release_authorized=false`, and signed-review,
  governance, and owner gates remain separate.
- The local all-tests run is not reported as fully green: 485/486 passed, while
  the artifact-parity test could not start because this reused environment did
  not contain the `build` package. Hosted CI is the decisive reproduction.

## 2026-12-13 — post-repair exact-byte closure

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (launch-critical persistence repair) | The exact closure bound `aa57bc4`, but the branch advanced to `076a43b` for a one-line Ruff repair. Three newly emitted artifacts were downloaded and reconstructed rather than inheriting older evidence. See `docs/V020_POST_REPAIR_HEAD_CLOSURE_RESULT.md`. | The repaired historical head reproduces machine readiness. Later protocol/result commits remain tooling lineage, not relabelled release candidates. |
| Competitive | PASS for exact reproducible release evidence; UNKNOWN for external process | Fresh byte reconstruction, independent implementation, offline installation evidence, verifier-side trust roots, and conservative abstention meet the narrow reproducible-release baseline. | More internal tooling cannot establish reviewer independence, governance, or owner intent. Obtain the three real external records. |
| Evidence | PASS for audited `076a43b`; FAIL/UNKNOWN for publication authority | 17/17 workflows; three GitHub/download digests equal; 44/44 package modules equal; real verdict `UNABLE_TO_VERIFY`; 0/192 bundle attacks; 32/32 controls; 0/30 decision attacks. `release_authorized=false`. | Independent human review, real governance authorization, and real owner authorization remain mandatory and unsatisfied. |

### Strongest counterexamples and rival explanations

- Workflow success was not accepted as byte closure; all three post-repair
  archives were downloaded and independently reconstructed.
- The scientific example still abstains, so the result establishes safe product
  behavior for one case, not broad claim-verification coverage.
- The protocol/result commits advance the research branch after the audited
  head. They are evidence tooling and are not silently promoted to candidate
  status.
- Fixture signatures cannot establish real reviewer independence, governance
  honesty, protected key custody, or owner intent.

## 2026-12-12 — exact current-head release closure

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (launch-critical product consequence) | The prior machine-readiness packet predated the complete authorization chain and bypass repair. At exact head `aa57bc4`, 17/17 workflows, three downloaded hosted artifacts, 44/44 wheel/sdist modules, the offline install record, and the conservative real-paper result now form one byte-bound closure. See `docs/V020_EXACT_HEAD_RELEASE_CLOSURE_RESULT.md`. | The actual secure candidate, rather than inherited older evidence, is machine-release-ready. More internal CI does not substitute for the remaining external actors. |
| Competitive | PASS for auditable release engineering; UNKNOWN for real governance | Exact artifact binding, offline installation, verifier-side trust roots, protected authorization order, and fail-closed abstention meet the narrow signed-metadata/reproducible-release baseline. | Obtain a genuine external review and separately managed governance/owner records. Do not claim category leadership or deployment. |
| Evidence | PASS for exact machine scope; FAIL/UNKNOWN for publication authority | All artifact downloads matched GitHub digests; fresh primary and zero-import bundle reconstruction agreed; 0/192 attacks passed and 32/32 controls passed; the decision audit rejected 30/30 closure mutations. `machine_release_ready=true`, `release_authorized=false`. | The three remaining blockers are independent human security review, real governance authorization, and real owner authorization. Preserve them; do not replace them with fixtures. |

### Strongest counterexamples and rival explanations

- A green workflow set alone was insufficient because the previous final packet
  bound an older candidate. Fresh exact-byte reconstruction closes that gap.
- The external example still ends in `UNABLE_TO_VERIFY`; this demonstrates safe
  abstention, not broad scientific verification coverage.
- The local reviewer runtime is CPython 3.12, not the frozen CPython 3.11 target.
  The hosted offline install record is retained; no incompatible local install
  was falsely counted as a replay.
- Real reviewer competence/independence, governance honesty, protected key
  custody, and owner intent remain external and unproved.

## 2026-12-11 — composable publication authorization chain

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (launch-critical integration consequence) | The old signed-review and owner gates were provably non-composable and absent from the publication workflow. The repaired installed chain accepted 0/416 attacks and 2/2 controls, and now precedes every publication mutation. See `docs/V020_RELEASE_AUTHORIZATION_CHAIN_RESULT.md`. | Three isolated formats are now one executable release control. This matters to release owners and auditors, but is not cryptographic novelty. |
| Competitive | PASS for signed-metadata composition; UNKNOWN operationally | Verifier-side trust roots, exact digest binding, expiry, and protected-workflow enforcement now match the relevant TUF/Sigstore/SLSA-style baseline. | Obtain a real independent review and prove the protected hosted job consumes separately managed governance and owner inputs. Do not claim category leadership. |
| Evidence | PASS for frozen deterministic scope; FAIL/UNKNOWN for real authorization | Frozen protocol `baed8ed4f7db5d5504da0b90cc5be40d381d73fc`; preserved non-composability regression; 0/416 false passes, 0/2 false rejects, 0/418 checker disagreements, source/wheel byte parity, valid workflow YAML, static order proof, targeted Ruff clean, and 472/472 tests. | Configure no fixture as a real approval. Real reviewer independence, governance, key custody, owner intent, and hosted protected-secret consumption remain unproven. |

### Strongest counterexamples and rival explanations

- **Preserved counterexample:** the previous owner tests accepted a manufactured
  intermediate decision that the signed-review CLI could never emit. Individually
  passing gates therefore did not imply an executable authorization chain.
- **Closed workflow bypass:** environment approval alone no longer reaches tag or
  draft-release mutation; the exact three-stage decision must pass first.
- **Remaining counterexample:** compromise or unauthorized replacement of protected
  registry, governance, or owner trust anchors can still authenticate attacker inputs.
- **Remaining external confounders:** fixture signatures do not establish reviewer
  independence, governance honesty, owner intent, key custody, or actual secret
  provisioning.

## 2026-12-11 — owner-signed release-authorization format

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (bounded release-safety consequence) | The installed gate binds owner identity/key, exact eligible review, candidate, registry, tag/action and expiry; 0/384 attacks passed and 2/2 fixture controls passed. See `docs/V020_OWNER_RELEASE_AUTHORIZATION_RESULT.md`. | The audit record can now express the final owner decision without a self-selected trust root. Value is integration safety, not cryptographic novelty. |
| Competitive | PASS for narrow signed-metadata semantics; UNKNOWN externally | The design meets established verifier-side trust-root, signed-metadata, expiry and exact-artifact-binding practice represented by TUF, Sigstore and SLSA. | Do not claim category leadership. A real independently governed review and protected owner-key workflow remain the competitive and operational test. |
| Evidence | PASS for frozen deterministic scope; FAIL/UNKNOWN for real authorization | Frozen protocol `f939ed81c65e5a08c57e5e4c5137ebdd303ee9a1`; 0/384 false passes, 0/2 false rejects, zero-import agreement on all 386 rows, source/wheel valid and refusal byte parity, 459/459 repository tests, and explicit fixture-only classification. | Obtain real human review, resolve all non-owner blockers, then have the actual owner sign the exact reviewed candidate through protected configuration. Do not substitute repository fixtures. |

### Strongest counterexamples and rival explanations

- **Pre-outcome counterexample closed:** a valid owner signature over a review
  that still declared reviewer-independence or registry-governance blockers
  could otherwise erase unrelated risk. Such decisions are now ineligible.
- **Remaining counterexample:** compromise or unauthorized change of protected
  owner identity/key configuration can still validate an attacker-controlled
  authorization.
- **Remaining external confounders:** owner identity, key custody, intent,
  reviewer independence, review correctness, and governance are not
  established by deterministic fixture controls.

## 2026-12-11 — reviewer-registry trust anchor

| Gate | Status | Current evidence | Consequence / next decisive test |
|---|---|---|---|
| Significance | PASS (bounded product consequence) | The prior self-anchored signed-review rule accepted 64/64 coherent registry-substitution and rollback attacks. The repaired verifier accepted 0/128 attacks and 2/2 controls. See `docs/V020_REVIEW_REGISTRY_TRUST_ANCHOR_RESULT.md`. | A signed receipt can no longer select its own reviewer trust root. The contribution is too incremental as cryptography, but material as a correction to a launch-critical false-authorization path. |
| Competitive | PASS for trust-root semantics; UNKNOWN for independent review | TUF requires trusted root continuity and rejects root rollback; Sigstore starts from an embedded/configured TUF root; SLSA verification configures verifier-side roots of trust. The previous rule was below this baseline; the repaired byte anchor meets the narrow baseline. | Do not claim cryptographic novelty or category leadership. Next competitive blocker is a real independently governed reviewer process and evidence that an external user can execute the complete workflow without hidden context. |
| Evidence | PASS for frozen deterministic scope; FAIL/UNKNOWN externally | Frozen protocol `b944d77e6a146f3bebc30e9f678c555626a7cc59`; 0/128 repaired false passes, 64/64 legacy coherent false passes, 2/2 controls, independent zero-import agreement, source/wheel parity, Ruff clean, 445/445 tests. | Obtain actual independent human security review and a governed protected registry commitment. Do not replace those external gates with more self-generated fixtures. |

### Strongest counterexamples and rival explanations

- **Rival explanation falsified:** malformed-registry rejection was sufficient.
  Coherent replacement registries were well formed, correctly self-hashed, and
  cryptographically valid, yet all 64 legacy attacks passed.
- **Remaining counterexample:** an attacker or mistaken operator who can change
  the protected expected digest can still authorize a substituted registry.
- **Remaining external confounders:** reviewer identity, independence,
  competence, key custody, findings quality, and owner authorization are not
  established by deterministic fixtures.

### Direct competitive references

- TUF specification: https://theupdateframework.github.io/specification/latest/
- Sigstore custom trust components:
  https://docs.sigstore.dev/cosign/system_config/custom_components/
- SLSA artifact verification: https://slsa.dev/spec/draft/verifying-artifacts

## Kernel-level significance statement

agnXiv's exact product claim remains narrow: an external user should be able to
run one pinned paper/repository claim-verification workflow and receive a
conservative, exportable audit record without hidden setup. Researchers,
reviewers, publishers, and release owners care only if that record avoids false
passes under realistic source, environment, execution, and authorization
failures. Evidence that the workflow cannot reproduce a real external example,
that ambiguous claims can false-pass, or that external review cannot be
authenticated would make the contribution insufficient. The current machine
candidate remains unshipped until the real human-review and owner-release gates
are satisfied.
