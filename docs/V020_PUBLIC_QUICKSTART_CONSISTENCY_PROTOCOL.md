# Frozen protocol: v0.2.0 public quickstart identity consistency

Date frozen: 2026-12-02 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

## Release blocker

The release-facing page `docs/releases/v0.2.0.md` currently advertises a
different arXiv paper, repository string, and repository commit from the
external workflow that actually passed the hosted CLI acceptance gate.  A
first-time user following that page would therefore enter an unaudited path.

This is a product-release blocker, not editorial polish: "shipped" requires an
external user to complete the real workflow without hidden context.

## Canonical public example

The identity tuple is frozen from the exact hosted acceptance workflow and the
already reviewed release notes:

- repository: `synthiumjp/metacognitive-monitoring-battery`
- repository commit:
  `2f83d0fa506e7af2b72ca191b65ce42e07c9e185`
- arXiv version: `2604.15702v2`
- expected manuscript SHA-256:
  `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`
- expected measured value: `0.504`
- reported value: `0.51`
- provisional numeric verdict: `CONTRADICTED`
- final bounded verdict: `UNABLE_TO_VERIFY` / `needs_review`

The workflow source is
`.github/workflows/cli-real-paper-acceptance.yml`; hosted run
`46878685835` passed at candidate commit
`1d2169442d6546782c7c5dec94e0fd56adc27b7c`.

## Prospectively frozen gate

A zero-dependency checker must:

1. parse the canonical identity tuple from the acceptance workflow;
2. require the same tuple in `README.md`,
   `docs/CLI_EXTERNAL_VERIFICATION_RELEASE_GATE.md`,
   `docs/RELEASE_NOTES_0_2_0.md`, and `docs/releases/v0.2.0.md`;
3. require every release-facing `agnxiv verify-external` example to include
   the manuscript digest rather than silently omitting it;
4. reject the stale paper/repository/ref tuple currently present in the
   candidate release page;
5. require the bounded `UNABLE_TO_VERIFY` language and forbid claims that the
   paper was broadly verified;
6. emit a machine-readable result and an independently recomputed audit.

## Adversarial matrix

For each of the four identity fields, mutate one character in each checked
document and require rejection.  Also test missing digest, stale repository,
unversioned arXiv identifier, mismatched commit, and overclaiming
`VERIFIED`.

Zero false passes are required.  Valid controls must accept the exact canonical
tuple.

## Scope

This gate proves documentation-to-hosted-example identity consistency.  It
does not rerun the paper, authorize a merge or release, establish broad paper
coverage, or make a deployment claim.  The hosted execution and package
artifact remain separate evidence.
