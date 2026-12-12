# Release process

AgnXiv releases are generated only from `main` by
`.github/workflows/release.yml`.

## Contract

1. The version in `pyproject.toml` and `src/agnxiv/__init__.py` must match
   stable Semantic Versioning.
2. `CHANGELOG.md` and `docs/releases/v<version>.md` must exist before merge.
3. The mainline commit must be cryptographically verified and associated with a
   merged pull request.
4. External GitHub Actions must be pinned to immutable commit SHAs and checkout
   credentials must not persist.
5. The full test suite, scientific safety benchmarks, reproducible package
   build, package metadata check, service-image vulnerability scan, SBOM
   generation, and release contract must pass.
6. Release artifacts receive SHA-256 checksums and GitHub build-provenance
   attestations.
7. Publication runs behind the protected `agnxiv-release` environment. The
   workflow creates or repairs a same-commit draft release, re-downloads every
   asset through GitHub's release API, verifies the closed asset set,
   checksums, manifest and release gates, independently reconstructs the
   downloaded external audit's pinned scientific identity, execution integrity,
   measured evidence, and conservative abstention, then clean-installs the
   downloaded wheel before making the release public.
8. A failed same-commit draft is recoverable on the next run. A tag-only state,
   wrong-target draft, or already-public release is never overwritten.
9. If a release for the current version already exists, subsequent mainline
   commits do not create another release. A new release requires an explicit
   version bump and matching changelog/release notes.

## Version changes

Version bumps should be isolated and reviewed. Do not reuse or move an existing
release tag. A same-commit draft may be repaired and fully reverified. If a tag
exists without a GitHub Release, or a draft targets another commit, the
workflow fails closed rather than guessing how to recover.

## Main branch policy

Repository automation rejects release of direct/unverified mainline commits,
and `.github/workflows/mainline-policy.yml` flags any main commit that is not
a verified merged-PR commit.

GitHub branch protection/rulesets are an account-level control and should also
require pull requests, block force-pushes/deletion, require signed commits, and
require the production/test/security/release-policy checks. The repository
connection used by ChatGPT does not expose administration writes, so the
desired rules are documented in `docs/MAIN_BRANCH_RULESET.md`.
