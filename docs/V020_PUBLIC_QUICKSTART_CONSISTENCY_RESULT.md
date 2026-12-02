# v0.2.0 public quickstart consistency gate result

Date: 2026-12-02 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Frozen protocol: `1eaeea247383ab5fee93dbdecd6d22033658891e`

## Preserved onboarding blocker

The candidate release page advertised:

- `2305.10601v2`;
- `github.com/robustness-gym/metacognitive-monitoring`; and
- repository ref `2f83d0fa81bc102675de7e15af9a45056879b494`.

That tuple was not the public external example exercised by the passing hosted
CLI acceptance workflow. A first user following the release page would
therefore enter an unaudited path. The page also omitted the expected
manuscript digest from its command.

## Repair

Every release-facing quickstart now binds the same hosted example:

- repository: `synthiumjp/metacognitive-monitoring-battery`;
- repository ref:
  `2f83d0fa506e7af2b72ca191b65ce42e07c9e185`;
- arXiv version: `2604.15702v2`;
- manuscript SHA-256:
  `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`.

The candidate page now states the observed `0.504` versus reported `0.51`,
the narrow provisional `CONTRADICTED` comparison, and the final bounded
`UNABLE_TO_VERIFY` / `needs_review` outcome. It explicitly disclaims
whole-paper verification or falsification.

## Executable gate

`scripts/check_v020_public_quickstart.py` parses the canonical tuple from the
hosted acceptance workflow and requires it in:

- `README.md`;
- `docs/CLI_EXTERNAL_VERIFICATION_RELEASE_GATE.md`;
- `docs/RELEASE_NOTES_0_2_0.md`; and
- `docs/releases/v0.2.0.md`.

It also requires the public command, manuscript digest, bounded final verdict,
and absence of every stale identity.

The independent audit mutates every identity field in every checked document,
injects each stale identity, removes the bounded verdict, and mutates every
workflow identity. All 36 attacks were rejected; the valid control was
accepted. False passes: 0. False rejects: 0.

## Preserved audit-harness correction

The first local mutation pass changed only the first occurrence of each field.
Three documents repeated a valid identity elsewhere, so three attacks still
passed the checker. This was a flaw in the audit mutation, not a product
acceptance: the valid identity remained present. The audit was corrected to
mutate every occurrence before final scoring, and the preliminary result is
preserved here rather than silently discarded.

## Product consequence

An external user can now copy one release-facing command and reach the exact
paper, repository commit, manuscript digest, and bounded verdict path already
exercised by hosted acceptance. The release gate fails closed if those
instructions drift.

This closes the documentation-to-hosted-example identity gate. It does not
authorize merge, tag, release, PyPI publication, or deployment. Exact-head
hosted tests for this new gate remain required.
