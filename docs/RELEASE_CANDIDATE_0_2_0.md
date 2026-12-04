# v0.2.0 release-candidate gate

This gate turns the reviewed research branch into reproducible candidate
artifacts without creating a public tag or claiming a deployment.

The hosted workflow must:

1. build both the wheel and source archive from one exact commit;
2. install only the wheel into a fresh virtual environment with the PDF extra;
3. confirm package metadata reports version 0.2.0 and all dependencies are
   consistent;
4. pass the machine-readiness check, including the Docker daemon;
5. complete the pinned external paper/repository workflow from the installed
   wheel;
6. reproduce the measured value 0.504 for the paper's reported 0.51 while
   retaining the final conservative UNABLE_TO_VERIFY verdict;
7. emit a manifest binding the exact commit, distribution hashes, audit-record
   hash, and bounded acceptance outcome; and
8. preserve both distributions, the audit record, and manifest as one hosted
   artifact.
9. build a deterministic five-file reviewer bundle, independently reconstruct
   its commit, artifact, package, paper, repository, execution, and verdict
   bindings, and preserve a zero-false-pass adversarial audit separately.

A passing candidate is necessary but not sufficient for release. It does not
authorize merging PR #50, creating a tag, publishing to PyPI, claiming a hosted
deployment, or broadening scientific coverage. Those remain explicit human
review and release decisions.

The final exact-byte machine-readiness packet for candidate
`3434886677cdace262a0ebbc84a4adf85b942bbf` now passes, including the closed
offline wheelhouse. This changes the automated machine gate to ready; it does
not change the authorization rule. Independent human security review remains
pending and `release_authorized=false`. See
`docs/V020_FINAL_MACHINE_READINESS_RESULT.md`.

## Exact-head evidence

Run `46212499344` passed at commit
`f8e3e43d733972296bdd85b500c79e77eab33022`. Its downloaded candidate archive
matched GitHub's SHA-256
`b4e0c23763a9efd1b6174d4e6e0abba52b5953cf66e104efdf33beee74769d68`.
The commit-bound manifest records a clean wheel install, dependency consistency,
ready sandbox prerequisites, source-to-wheel byte identity, a completed pinned
external-paper workflow, and conservative `UNABLE_TO_VERIFY` with no false
pass. The exact-head service-image, security-audit, production-gate, test, and
external-benchmark workflows also passed. See
`docs/V020_SERVICE_IMAGE_PAM_ZSTD_RESULT.md` for bounded evidence and hashes.

The downloaded artifact was subsequently checked by two independent
reconstruction paths at protocol commit `edb12e471e1384720f1aa6063a72ebbf4b9a8ae6`.
All 39 wheel Python modules matched all 39 sdist modules byte-for-byte; the
verifier rejected 192/192 frozen mutations and accepted 32/32 serialization
controls. See `docs/V020_RELEASE_CANDIDATE_BUNDLE_AUDIT_RESULT.md`.
