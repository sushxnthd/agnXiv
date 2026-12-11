# Research quality gate ledger

This ledger records the current significance, competitive, and evidence gates
for agnXiv's single active v0.2.0 validation/production kernel. It is cumulative;
the status changes only when durable evidence changes the assessment.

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
