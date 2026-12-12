# v0.2.0 publication-gate external-audit binding result

> Historical-scope correction (2026-12-12 UTC): the 64-case preflight and
> 16,384-case asset matrices below remain valid evidence for the retired
> `publish-v0.2.0.yml` implementation. That workflow was later found to bypass
> the signed-review/governance/owner chain and was deleted. The independent
> audit now preserves these matrices as historical evidence while separately
> requiring that the legacy path is absent and that the sole live mutation path
> is `.github/workflows/release.yml`, with the complete authorization chain and
> downloaded-asset gate ordered before publication.

## Product consequence

The manual v0.2.0 publisher now delegates its security-critical decisions to a
checked-in executable policy before draft creation and before publication.
The repaired gate additionally reconstructs the downloaded external scientific
audit rather than trusting its manifest entry and a separate summary
assertion. This closes a false-pass path at the final public transition.

## Preserved falsification

At parent commit
`fbeed3b805a20132d749177cea7c9a5d6b5605d3`, the gate accepted a bundle
whose external audit had been changed to a definitive `VERIFIED` result
after its manifest digest and GitHub metadata size were rebound. The release
manifest still separately asserted
`final_verdict=UNABLE_TO_VERIFY,false_pass=false`, and the gate trusted that
summary without parsing the contradictory scientific record.

The exact counterexample is preserved in
`results/v020_release_publication_gate/external_audit_binding_falsification.json`.
After repair, the same digest-consistent mutation is rejected with
`external final verdict is not conservative abstention`.

## Fail-closed preflight

Publication authorization requires the exact confirmation phrase, a lowercase
40-character candidate commit equal to the current persistent branch head, no
existing public release, and exact target binding for draft/tag-only recovery.

The exhaustive matrix covered all 64 combinations of confirmation, commit
format, branch-head equality, release state, and target binding. Exactly three
safe controls passed; all 61 unsafe states were rejected.

| Matrix | Cases | Accepted controls | Rejected | False passes | False rejects |
|---|---:|---:|---:|---:|---:|
| Preflight authorization | 64 | 3 | 61 | 0 | 0 |

## Fail-closed draft-asset and scientific-audit gate

After the workflow creates or repairs a draft release, publication requires:

- exactly five named release assets, with no missing, duplicate, partial, or
  extra asset;
- exact GitHub metadata sizes for all downloaded assets;
- manifest schema, version, tag, candidate commit, and draft-only state;
- final conservative manifest assertion and `false_pass=false`;
- exact wheel, source distribution, parity report, and external-audit hashes;
- reconstructed source-to-wheel parity bindings; and
- reconstruction of the pinned arXiv/manuscript/repository identity, execution
  integrity, explicit observation method, measured values, provisional
  contradiction, and final conservative abstention from the external audit.

The post-draft matrix independently toggled fourteen safety invariants,
including external verdict semantics and external identity integrity, covering
all 16,384 combinations. Only the all-valid state passed. Every one of the
16,383 mutated states was rejected.

| Matrix | Cases | Accepted controls | Rejected | False passes | False rejects |
|---|---:|---:|---:|---:|---:|
| Draft assets, manifest, and scientific audit | 16,384 | 1 | 16,383 | 0 | 0 |

For the historical implementation, the independent audit originally verified
workflow order:

`preflight -> parity -> draft creation -> asset gate -> public release`.

That ordering claim is historical, not a statement that the retired workflow
remains live. The current audit checks the stronger mainline chain separately.

## Reproducibility

```bash
python scripts/verify_v020_release_publication_gate.py matrix
python scripts/audit_v020_release_publication_gate.py
pytest -q tests/test_v020_publication_workflow.py \
  tests/test_v020_release_publication_gate.py
```

- Primary result SHA-256:
  `5c2dde7d65387fbefeb63b211e07e22778acc01912514594269454ad473d7f8c`.
- Independent audit SHA-256:
  `92d1eda61cdcf2738792da81da888dec555a6a6e56a1d1681df7ef6d2fad22a9`
  (schema 2 migration after retirement of the legacy workflow).
- The primary and independent matrices agreed exactly.
- The focused semantic false-pass regression passed directly.
- Hosted exact-head tests remain required and are not claimed yet.

## Boundaries

This proves the behavior of the modeled release authorization, asset states,
and frozen external-paper audit contract. It does not prove GitHub, the
runner, repository administrators, or the external paper are honest. The
workflow still requires explicit manual dispatch and the protected
`agnxiv-release` environment. No merge, tag, public release, PyPI
publication, or deployment was performed.
