# v0.2.0 source-to-wheel artifact parity result

## Frozen question and tested revision

The protocol in `docs/V020_ARTIFACT_PARITY_PROTOCOL.md` was committed before
implementation at `969d6458312e66ae326242f6b707677a27118d60`. The experiment
then built implementation commit
`96e0f9eeb73c54611e8fc341f0427be24196a018` with `build==1.3.0`,
`hatchling==1.33.0`, and `SOURCE_DATE_EPOCH=0`; safely extracted its sdist;
and rebuilt the wheel from that extracted source with the same pinned backend.

## Exact result

- The checkout wheel and sdist-rebuilt wheel were byte-identical.
- Both wheel SHA-256 values were
  `3c07219524344f4dd424ba05f4e2142bc9e7d8f4d487ea700f7cdd13c73fd59e`.
- The sdist SHA-256 was
  `94bcca016cf341f28656f07cb186609caa7918217aece2b0fafe7c32ed7a235b`.
- All 491 sdist members were regular files or directories below the single
  `agnxiv-0.2.0/` root; no link, special file, absolute path, or traversal
  member was accepted.
- Each wheel had 44 members and 44 `RECORD` rows. Every non-`RECORD` row had
  the expected URL-safe SHA-256 digest and byte count, and the `RECORD`
  self-row was unhashed as required.
- Version `0.2.0`, the `agnxiv = agnxiv.cli:app` console entry point, and
  `agnxiv/cli.py` were present.
- A separately implemented zero-production-import audit repeated safe
  extraction, rebuilding, byte comparison, and ZIP CRC validation and passed.
- The publication adversarial matrix now toggles 12 invariants across all
  4,096 states. Exactly one valid control passed; 4,095 invalid states were
  rejected, with zero false passes and zero false rejects. Its independent
  Boolean audit also passed.

Raw and derived evidence is preserved in `results/v020_artifact_parity/` and
`results/v020_release_publication_gate/`.

## Product consequence

Both the candidate and manual publication workflows now fail closed unless the
sdist reconstructs the exact wheel. They retain a commit-bound parity report,
include it in the release manifest, and re-check its commit and wheel/sdist
hash bindings after draft assets are downloaded from GitHub.

## Bounded claim and remaining release blockers

This closes the frozen source-to-wheel parity gate for the tested deterministic
build configuration. It does not establish that GitHub-hosted runners are
trustworthy, that every future backend produces reproducible archives, that
the external-paper verification claim is correct beyond its recorded bounded
evidence, or that the release is ready for PyPI. It does not authorize merging
draft PR #50 or publishing v0.2.0. A public release still requires the branch
CI to reproduce this result, independent review of the complete candidate,
explicit manual authorization, draft-asset re-verification, and preservation
of the resulting hosted-job evidence.
