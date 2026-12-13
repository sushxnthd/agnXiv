# v0.2.0 current-head byte audit protocol

Frozen: 2026-12-03 UTC  
Protocol commit: this file's first commit  
Target source head: `5f05da77681dd14c26879d792360454148a0f551`  
Implementation-audited ancestor: `e745c7d4014dbe3af919d9796b9ebc6f368505bc`  
Target workflow run: `47062902814` (`v0.2.0 release candidate`)  
Research branch: `hardening/scoped-environment-recovery`  
Draft PR: #50

## Question

Can an independent consumer retrieve and byte-audit the exact current-head candidate and review artifacts without relying on repository-local assertions or hidden context?

This protocol is frozen before the target workflow has completed and before its artifact bytes have been inspected.

## Fixed selection rule

1. Wait for workflow run `47062902814` to reach a terminal state.
2. If the run is not successful, record that terminal result and stop. Do not substitute another run.
3. Enumerate every artifact attached to that run. Select only the release-candidate archive and the independent-review archive produced by the workflow.
4. Download each selected artifact through the public GitHub Actions artifact endpoint exposed to this automation. Record artifact IDs, names, sizes, expiry metadata, outer ZIP SHA-256 values, and every transport failure.
5. Do not substitute archives from an earlier commit, a local rebuild, a release registry, or an unrecorded URL.

## Independent checks

The consumer must fail closed unless all applicable checks pass:

- safe archive paths, no duplicate members, and exact expected member sets;
- candidate identity binds the pull-request head to the target source head;
- manifest, parity report, external audit, review report, independent audit, and stress report are internally consistent;
- manifest sizes and SHA-256 values match the downloaded bytes;
- wheel and sdist Python modules are byte-identical;
- review bundle bytes match the candidate artifacts it claims to review;
- real external-paper identity remains pinned to arXiv `2604.15702v2`, manuscript SHA-256 `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`, and repository commit `2f83d0fa506e7af2b72ca191b65ce42e07c9e185`;
- the two ambiguous observations remain conservatively `UNABLE_TO_VERIFY`;
- the adversarial stress report contains zero false passes;
- a clean installation of the downloaded wheel exposes version `0.2.0`, a working CLI help surface, and a fail-closed doctor result when required capabilities are absent.

## Predeclared outcomes

- **PASS**: both archives are retrievable and every check passes.
- **FAIL-TRANSPORT**: the successful target run exposes artifacts but either archive cannot be retrieved after three separately recorded attempts.
- **FAIL-CONTENT**: bytes are retrieved but any required check fails.
- **INCOMPLETE**: the target workflow is still nonterminal when this run ends.

No outcome authorizes a merge, tag, registry publication, GitHub release, or deployment. Even PASS only removes the machine blocker `current_head_independent_byte_audit_unavailable`; independent human review remains required. Negative and incomplete results are preserved.
