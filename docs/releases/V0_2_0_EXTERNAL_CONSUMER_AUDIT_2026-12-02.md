# v0.2.0 external-consumer artifact audit

Date: 2026-12-02 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

## Audit target

The audit downloaded GitHub Actions artifact `15572939407`,
`agnxiv-v0.2.0-release-candidate`, without using the source checkout.  Its
downloaded ZIP SHA-256 was
`a7d3613594fa626c275c8f389642acf5cbb228bfd4177ba7b3aaaab45ce1cadc`,
exactly matching GitHub's recorded artifact digest.

The embedded candidate identity bound the wheel to persistent branch head
`03a570e545e7b625d5c4c89980372c7754ca90a8`; the wheel and source archive
hashes matched the embedded release manifest and source-to-wheel parity record.

## External installation result

The wheel was installed into a fresh Python 3.12 virtual environment outside
the repository.  Dependency resolution, `pip check`, public CLI discovery,
and `agnxiv --help` all passed.

`agnxiv doctor` correctly refused to claim readiness because this independent
runner did not expose Docker or the optional PDF extra.  This is the intended
fail-closed behavior; no live external-paper execution is claimed on this
runner.  The artifact already contained the hosted, pinned arXiv/repository
audit and its conservative `UNABLE_TO_VERIFY` result.

## Preserved release blocker

Replaying the two recorded quantitative observations through the installed
public `verify-number` command found a high-impact audit-integrity defect.
Both verdicts were correctly `CONTRADICTED`, so there was no false pass, but
their rationale strings asserted the opposite numeric relation:

- `|0.504 - 0.51| = 0.006 <= allowed slack 0.0051`
- `|0.67 - 0.68| = 0.01 <= allowed slack 0.0068`

The comparison sign was hard-coded independently of the verdict.  The same
problem affected failed `at_least` and `at_most` policies.  Because exported
audit records must be internally self-consistent, this was treated as a
release blocker rather than cosmetic text.

## Repair

The formatter now emits both numeric operands and an explicit
`comparison satisfied` or `comparison violated` status derived from the exact
same boolean used for the verdict.  Regression tests cover passing and failing
`approx`, `at_least`, and `at_most` policies, including the two external-paper
boundary values.

A fresh local wheel was then rebuilt with the repository's pinned
`build==1.3.0` and `hatchling==1.33.0`, installed over the consumer
environment, and both external observations were replayed.  They remained
`CONTRADICTED` and now emitted `comparison violated`; the repaired wheel's
SHA-256 was
`f7b7bb9517c70c5c1462bf2eaa022328849a630b9f90127807cf0b944dbcdbf9`.
The complete repository test suite and targeted Ruff checks passed.

The raw consumer-audit record is preserved at
`results/v0_2_0_external_consumer_audit/audit.json`.  No tag, release, merge,
or deployment was performed.  A rebuilt hosted candidate and exact-head CI
remain required before human release review.
