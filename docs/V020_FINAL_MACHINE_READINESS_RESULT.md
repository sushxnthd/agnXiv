# v0.2.0 final machine-readiness result

Date: 2026-12-04 UTC

Candidate: `3434886677cdace262a0ebbc84a4adf85b942bbf`

Frozen protocol: `f9080fa32d74f4dda9c839319a544f1f4a8feda9`

## Decision

The frozen candidate passes every automated release-readiness condition in the
protocol:

```text
machine_release_ready = true
machine_blockers = []
release_authorized = false
publication_blockers = ["independent_human_security_review_pending"]
```

This closes the machine gate only. It does not authorize a merge, tag, release,
publication, PyPI upload, or deployment. PR #50 remains open, draft, and
unmerged; public `v0.2.0` remains absent.

## Exact evidence

- All 17 expected workflows completed successfully at the candidate commit.
- Candidate artifact `15766191089`:
  `a4b9dfdf86d2f33f184a744f57fafa07e706d1923762fc3c68a09bc58507b782`.
- Independent-review artifact `15763769298`:
  `9baaf9a9262efb66445ecbf980016b5a4daa260cb7a43accd06b90fbc513c429`.
- Offline-wheelhouse artifact `15764533959`:
  `73ddd2aa61bb495188dbb81bb38ac28586f40b78f0cf86f9d8171d80ed980201`.
- The fresh byte audit matched 43/43 wheel and sdist Python modules, reproduced
  both pinned external identities, retained both real outcomes as
  `UNABLE_TO_VERIFY`, rejected all 192 stress attacks, and accepted all 32
  controls.
- The closed CPython 3.11/Linux/x86_64 wheelhouse installed with `--no-index`;
  `pip check`, version `0.2.0`, CLI help, and `agnxiv doctor ready=true` passed.
  Its independent six-family matrix rejected all 192 mutations.

## Reproducible decision packet

The primary verifier and a zero-primary-import reconstruction agree. The
independent reconstruction rejected 38/38 decision mutations with zero false
passes. A synthetic valid approved-review control removes the review blocker
but still does not set `release_authorized=true`, preserving explicit owner
authorization as a separate action. Both checkers contain no optimizable
assertions, and normal and `python -O` results are byte-identical.

| File | SHA-256 |
| --- | --- |
| `input.json` | `230c0130c41a5f8c5ce05d7ac10551a4622dab5726cb082e318622abd7af87b0` |
| `decision.json` | `3cd4da4f45079fdf1f5c182b1aeaf173f743bb1af1d05c14e31e3a0c8245c1b9` |
| `audit.json` | `8b2658ac291a349bc177fe0822e2a78103839e4d556c584e4503179cb4786a00` |
| primary verifier | `8d609eb539191b6efc7e5e8795c02fbf52e4619c5d9e09ec5b084dba10a187d7` |
| independent auditor | `932de0c8479c3a5ba8a0ebcab0b922b5af77035804c42788f8b4879561769a46` |

Local verification used the Python standard library because this clean review
environment did not provide pytest or Ruff: four unit tests passed, both
scripts compiled, the independent mutation audit passed, optimized outputs
matched, and `git diff --check` passed. The already-hosted 17-workflow evidence
binds the candidate, not these later evidence-only commits.

## Boundaries and remaining action

The result is bounded to the exact candidate bytes and the recorded
CPython 3.11/Linux/x86_64 environment. It does not establish other operating
systems, architectures, Python ABIs, arbitrary repositories, scientific truth,
reviewer competence, production deployment, or adoption. Independent human
security review and a separate explicit owner publication decision remain
mandatory.
