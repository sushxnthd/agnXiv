# Frozen protocol: v0.2.0 publication external-audit semantic binding

Date frozen: 2026-12-02 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Parent candidate head:
`fbeed3b805a20132d749177cea7c9a5d6b5605d3`

## Preserved release-safety falsification

The post-draft publication gate currently verifies the downloaded external
audit's filename, size, and manifest SHA-256, but does not reconstruct the
audit's scientific semantics. A mutation can therefore:

1. change the downloaded external audit to a definitive `VERIFIED` result;
2. update its size and digest in the release manifest and GitHub asset
   metadata; and
3. retain the manifest's separate
   `final_verdict=UNABLE_TO_VERIFY,false_pass=false` assertions.

The current modeled asset gate accepts that internally inconsistent bundle.
This is a scientific false pass at the final public transition even though all
cryptographic file bindings are internally consistent. The counterexample must
be preserved before repair.

## Frozen repair

The publication asset gate must independently parse the downloaded external
audit and require all of the following:

- schema `agnxiv.external-run/1`;
- status `needs_review`, no execution error, and readiness `ready=true`;
- exact arXiv identity `2604.15702v2`;
- exact manuscript SHA-256
  `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`
  with `identity_verified=true`;
- exact repository commit
  `2f83d0fa506e7af2b72ca191b65ce42e07c9e185` and `dirty=false`;
- successful execution with unchanged source and declared artifacts;
- explicit-regex observation selection;
- provisional measured verdict `CONTRADICTED`;
- final conservative verdict `UNABLE_TO_VERIFY`; and
- exact frozen evidence, expected `0.51` and observed `0.504`.

The release manifest's acceptance fields must still pass, but they may not
substitute for reconstructing the signed/downloaded scientific record.

## Prospectively frozen adversarial extension

Extend the exhaustive post-draft asset matrix with two independent dimensions:

1. external-audit semantic safety (safe abstention versus definitive false
   pass); and
2. external paper/repository identity integrity (correct versus substituted).

With the existing twelve binary asset invariants, the repaired matrix has
`2^14=16,384` cases. Exactly one all-valid control must pass; all 16,383
mutated cases must fail with zero false passes and zero false rejects.

## Independent verification

- Primary: repaired executable publication gate and full 16,384-case matrix.
- Independent audit: a zero-production-import implementation must reconstruct
  the same external-audit semantics and reproduce the matrix classification.
- Regression: preserve the explicit pre-repair false-pass fixture and prove it
  is rejected after repair.
- Hosted release, production, security, candidate, and test workflows must pass
  at the exact repaired head.

## Boundaries

This repair proves fail-closed behavior for the modeled release assets and the
frozen public example. It does not create or publish a release, authorize a
merge, prove GitHub administrators are honest, establish general scientific
correctness, or replace human review.
