# v0.2.0 composable release-authorization chain

Date: 2026-12-11 UTC

Status: **the deterministic chain and release-path enforcement passed; no real
review, authorization, tag, release, merge, or deployment occurred**.

> Correction (2026-12-12 UTC): this result established ordering inside
> `.github/workflows/release.yml`, but did not audit all other workflows. A later
> audit found a legacy publication dispatcher that bypassed this chain. That path
> is now removed and covered by a repository-wide static regression; see
> `docs/V020_LEGACY_PUBLICATION_BYPASS_RESULT.md`. The chain's deterministic test
> evidence remains valid, but the earlier repository-level enforcement claim was
> too broad.

Frozen protocol commit:
`baed8ed4f7db5d5504da0b90cc5be40d381d73fc`.

## Preserved negative result

The previous launch gates were individually tested but not composable. The real
`verify-signed-review-receipt` output always retained registry-governance and
reviewer-independence blockers, while `verify-owner-release-authorization`
accepted only an intermediate decision whose sole blocker was owner
authorization. Its tests constructed that sanitized intermediate object directly.
The release workflow invoked neither verifier. Therefore the prior machine gates
could not authorize an actual CLI-produced review and did not control publication.

This is preserved as a regression: an exact schema-2 signed-review decision is
categorically rejected by the owner gate.

## Implemented correction

The installed CLI now has an explicit
`verify-review-governance-authorization` transition. It requires an independently
configured Ed25519 governance identity and key commitment, verifies a bounded
authorization over the exact signed-review decision, candidate, registry, reviewer,
release contract, and validity window, and emits closed schema 3. It does not claim
to prove reviewer independence; it records a governance actor's authenticated
acceptance of the unresolved process risk. Only that governed decision can reach
the owner gate.

The protected `agnxiv-release` publication job now fails closed unless it can:

1. reconstruct all review, registry, governance, and owner inputs from protected
   environment secrets;
2. run the signed-review, governance, and owner verifiers in sequence;
3. confirm the decision binds the current `GITHUB_SHA` and release tag; and
4. confirm `release_authorized=true` with no remaining blockers before attestation,
   tag creation, draft-release creation, or publication.

Missing configuration cannot silently fall back to the old environment-approval
path. No real protected values were supplied during this experiment, so the public
release remains blocked.

## Frozen evidence

- 0/416 adversarial chain attempts accepted across 13 attack families;
- 2/2 valid-window controls accepted;
- 0/418 disagreements from an independent checker with no production import;
- the actual signed-review output was refused by the owner gate before governance
  and accepted through the complete fixture chain only after governance;
- the release contract statically proves all three CLI gates and current-candidate
  assertion precede the first tag or draft-release mutation;
- the modified release workflow parsed as YAML;
- source and clean-wheel governed decisions were byte-identical, SHA-256
  `0b4a7c3dfd6921e3203ffb05dbbb81e18d5507e67a521a58fa65fcfe5a7fbeef`;
- targeted Ruff checks passed; and
- all 472 repository tests passed.

The compressed stress corpus SHA-256 is
`7ffc3645fbcdbd85de06f986c944ce97b6db70272b47c7aa5670fd65eb5fc530`.
The audit record SHA-256 is
`aae284328cb33a22e2931b166c33d489e83a9861164fa22cbd0ce95f8b440540`.

## Significance, competition, and limitations

The result changes the practical release claim: three independently green-looking
gates are now one executable, fail-closed publication control. Release engineers and
external auditors care because the exact bytes produced by one installed command
are the bytes authenticated by the next, and the real mutation path consumes the
final decision. This is not a new cryptographic primitive or evidence of real
governance quality. The relevant competitive baseline is established signed-metadata
practice: verifier-side trust roots, exact artifact binding, expiry, and protected
workflow enforcement.

The experiment remains fixture-only. It does not establish reviewer competence or
independence, governance honesty, secure key custody, correct environment-secret
configuration, owner intent, or a real security review. A compromised protected
governance/owner configuration can still authorize attacker-controlled inputs. The
next decisive external gate is an actual independent review plus separately managed
governance and owner records for the exact candidate, followed by hosted evidence
that the protected job consumes them. Until then, shipping v0.2.0 is not authorized.

Reproduce:

```bash
python scripts/run_v020_release_authorization_chain_stress.py \
  --output results/v020_release_authorization_chain/stress.json.gz
python scripts/check_v020_release_authorization_chain.py \
  results/v020_release_authorization_chain/stress.json.gz \
  --output results/v020_release_authorization_chain/audit.json
python scripts/check_release_contract.py
pytest -q
```
