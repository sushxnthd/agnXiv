# Mainline draft-first publication gate

Date: 2026-11-30 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Frozen protocol: `bea1fb1a0866bd13754ff92b50972864d3eeaa3a`

## Preserved negative result

The independently audited manual publication workflow was draft-first, but it
was not present on the default branch and therefore could not be dispatched
before merge.  The actual default-branch `release.yml` took a different path:
after build and attestation it created an annotated tag and immediately
created a public release.  It did not re-download the GitHub-hosted assets,
verify the downloaded bytes, or clean-install the downloaded wheel before
publication.

This did not produce a false pass in an observed release—v0.2.0 remains
absent—but it left the real post-merge launch path weaker than the audited
manual path.

## Repair

The mainline release job now:

1. runs behind the protected `agnxiv-release` environment;
2. revalidates the exact current `main` commit;
3. rejects public, tag-only, stale, or wrong-target states;
4. creates or repairs a same-commit **draft** release;
5. uploads a closed five-asset set;
6. inventories and re-downloads every asset through GitHub's release API;
   asset names and numeric identifiers are validated before any download path
   is opened;
7. independently verifies metadata sizes, a closed checksum grammar, every
   downloaded SHA-256, manifest identity, distribution names, service inputs,
   and six release-critical gate states;
8. clean-installs and exercises the downloaded wheel; and
9. removes draft status only after every check succeeds.

A failed attempt can be safely retried when it leaves a draft targeting the
same commit.  A public release, different target, or tag-only partial state is
never overwritten.

The checked-in release contract now fails if any of the protected environment,
draft creation/repair, API re-download, downloaded verifier, wheel smoke, or
final publication steps disappears.

## Adversarial verification

The primary filesystem verifier and a zero-production-import in-memory audit
each evaluated 168 cases:

| implementation | attack cases | valid controls | false passes | false rejects |
|---|---:|---:|---:|---:|
| primary downloaded-asset verifier | 160 | 8 | 0 | 0 |
| independent in-memory audit | 160 | 8 | 0 | 0 |

The twenty attack families covered extra, missing, duplicate, incomplete, and
size-mismatched assets; malformed, duplicated, missing, traversal, absolute,
and incorrect checksum rows; post-checksum byte mutation; and independently
rehashed manifest substitutions affecting schema, version, tag, commit,
distribution set, service image, constraint digest, gate set, and gate value.

Nested-consistency attacks recomputed outer checksums and metadata, so the
inner semantic bindings—not incidental stale hashes—were exercised.

## Local verification

- Primary and independent artifacts reproduced byte-for-byte.
- Primary artifact SHA-256:
  `8b320e3328c2a46b52efa470127be4c0e4648639be6fd85fabed9a842a0e9866`.
- Independent audit SHA-256:
  `1dcfb1599efe47be73cef5a98a50b522f011afd8229aa0ee7c6e767e506452a9`.
- Seven targeted publication/release-contract tests passed.
- The complete 389-test suite passed with the service, PDF, build, and
  packaging dependencies installed.
- Targeted Ruff, Python compilation, release-contract validation, and workflow
  YAML parsing passed.

## Product consequence

Once PR #50 receives independent review and a human-authorized merge, the
default-branch workflow has a fail-closed, draft-first route to a public
installable GitHub release.  It no longer depends on a workflow that is absent
from the default branch, and it cannot expose unverified assets before its
downloaded wheel and evidence set pass.

## Claim boundary

No tag, release, PyPI publication, live deployment, or merge occurred.  This
gate does not establish that the protected environment is configured with the
intended reviewers, that GitHub is trustworthy, that administrator accounts
are secure, or that any scientific claim is correct.  The exact-head hosted
workflows must pass on the result commit, and independent human review plus an
explicit merge decision remain required.
