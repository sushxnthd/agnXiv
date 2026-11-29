# v0.2.0 release-candidate bundle audit result

## Outcome

The exact hosted candidate artifact from run
[`46212499344`](https://github.com/sushxnthd/agnXiv/actions/runs/46212499344)
passed two independent fail-closed reconstruction paths.

- GitHub artifact ID: `15289804115`
- GitHub artifact SHA-256:
  `b4e0c23763a9efd1b6174d4e6e0abba52b5953cf66e104efdf33beee74769d68`
- Candidate commit: `f8e3e43d733972296bdd85b500c79e77eab33022`
- Frozen protocol commit: `edb12e471e1384720f1aa6063a72ebbf4b9a8ae6`

The downloaded ZIP contained exactly five safe, uniquely named regular files.
Every manifest size and SHA-256 matched. The wheel and sdist both declared
version `0.2.0`; all 39 packaged Python modules were present on both sides and
were byte-identical. The independent checker did not import the primary
verifier.

The candidate bound the pinned external repository commit
`2f83d0fa506e7af2b72ca191b65ce42e07c9e185` and manuscript digest
`f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`.
Execution completed with unchanged source and artifacts, preserved the measured
0.504 value against the paper's 0.51, and retained the final conservative
`UNABLE_TO_VERIFY` verdict. No false pass was accepted.

## Adversarial falsification

The prospectively frozen matrix generated 192 mutations across 12 families:

- artifact-byte changes;
- missing and extra members;
- duplicate basenames and unsafe paths;
- manifest identity and artifact-binding changes;
- wheel/sdist version changes;
- source/wheel module changes;
- parity-report changes;
- external paper/repository identity changes;
- readiness and execution-integrity changes;
- definitive-verdict false passes; and
- manifest acceptance-assertion changes.

The verifier accepted **0/192 attacks**. It accepted **32/32 valid controls**
that varied member order, compression, and timestamps while preserving the
five payloads. This demonstrates that rejection does not depend only on the
outer download hash or one ZIP serialization.

## Durable evidence

- Primary review SHA-256:
  `c8fd394ac86ba3f419772668a2994ca0c2025d7b291c098d0b5067eb83234bc7`
- Independent audit SHA-256:
  `91ca4a4bd24703b137c13a2ee30757d0d11e20f5465e0f8ea0a89a3f42045de7`
- Stress matrix SHA-256:
  `5b0ea42455e61bd6fd4daf448b9c95a883be5e9f3e5178e58774bb258bc28108`
- Valid-control stream SHA-256:
  `eedb62f390bc7585b1ccd7334fda78852d019d01bd4618e593bab9d94807f07b`

Future candidate builds now create a deterministic five-file reviewer bundle,
run the primary verifier, run the independent checker, execute the adversarial
matrix, and preserve a separate independent-review artifact.

## Claim boundary

This closes a machine-audit gap in candidate review. It does not constitute
independent human review, resolve PR #50's merge conflict, authorize a merge or
publication, create a tag, publish to PyPI, prove live deployment, or establish
scientific correctness. A reviewed public release and explicit manual
publication decision remain required.
