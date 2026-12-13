# Protocol: independently audit the v0.2.0 candidate bundle

## Release question frozen before opening inner artifacts

The hosted release-candidate workflow passed and GitHub reports artifact
`15289804115` with archive SHA-256
`b4e0c23763a9efd1b6174d4e6e0abba52b5953cf66e104efdf33beee74769d68`
at candidate commit `f8e3e43d733972296bdd85b500c79e77eab33022`.
The workflow that produced the manifest is not an independent reviewer of its
own bundle. Can a downloaded candidate be accepted by a zero-trust,
fail-closed checker using only the ZIP bytes, the expected archive digest, and
the expected candidate commit?

## Frozen acceptance contract

The checker must require all of the following before returning `accepted`:

1. the downloaded ZIP matches the externally supplied GitHub artifact digest;
2. the archive has exactly five regular files, no unsafe path, no duplicate
   basename, and no unbounded expansion;
3. the manifest is unpublished, names version `0.2.0`, binds the exact expected
   40-hex commit, and lists exactly the wheel, sdist, parity report, and
   external audit;
4. every listed size and SHA-256 matches the corresponding archive member;
5. the wheel and sdist both declare version `0.2.0`;
6. every packaged Python source file in the sdist has a byte-identical wheel
   counterpart, with neither side silently omitting a Python module;
7. the parity report binds the same candidate commit and records a passing
   source-to-wheel comparison;
8. the external audit binds the pinned public repository commit and manuscript
   digest, completed with return code zero, preserved measured evidence, and
   ended in conservative `UNABLE_TO_VERIFY` with no false pass; and
9. the manifest acceptance block agrees with all independently reconstructed
   facts rather than acting as authority by assertion.

Unknown fields may be preserved, but missing required fields, wrong types, or
semantic disagreement must fail closed.

## Frozen adversarial matrix

Starting from the genuine downloaded bundle, generate at least 16 deterministic
mutations in each family while keeping the expected outer digest synchronized
where necessary so that inner checks—not merely the download hash—are tested:

- artifact byte mutation;
- omitted or extra archive member;
- duplicate basename or unsafe path;
- manifest commit/version/publication-state mutation;
- manifest size/hash/file-set mutation;
- wheel or sdist version mutation;
- source/wheel Python-module mismatch or omission;
- parity-report commit/pass mutation;
- external repository/manuscript identity mutation;
- external execution/readiness mutation;
- external definitive-verdict or false-pass mutation; and
- manifest-acceptance assertion mutation.

Require zero accepted attacks. Require at least 32 valid controls, including
member-order and compression-method variation, to pass. Preserve the real
bundle audit, mutation counts, rejection reasons, hashes, and any unexpected
acceptance.

## Product consequence and boundary

A pass makes the hosted candidate independently reviewable from one downloaded
artifact and two protected expected values. It closes a machine-audit gap; it
does not constitute independent human review, authorize PR merge or release,
create a public tag, publish to PyPI, establish live deployment, or prove the
scientific claim correct.
