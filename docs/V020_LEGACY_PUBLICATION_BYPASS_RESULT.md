# v0.2.0 legacy publication-bypass closure

Date: 2026-12-12 UTC

Audited candidate: `318c244344a1be3e5c713c3d8f4112e1c716eac9`

Status: **a fail-open publication path was found and removed; no tag, release,
merge, deployment, review, governance decision, or owner authorization occurred**.

## Preserved negative result

The protected `.github/workflows/release.yml` correctly executes the signed-review,
governance, and owner-authorization chain before its first tag or release mutation.
However, the repository also retained a manually dispatched
`.github/workflows/publish-v0.2.0.yml`. That legacy workflow granted
`contents: write` and could create, upload, and publish the v0.2.0 release after a
typed confirmation and branch-head equality check. It did not consume any of the
three authorization decisions.

Consequently, the earlier statement that the authorization chain controlled the
repository's publication path was false at repository scope. Its evidence was
valid only for the protected mainline workflow it inspected.

## Correction

The legacy workflow is deleted rather than maintained as a second security-critical
implementation. `scripts/check_release_contract.py` now scans every workflow other
than `.github/workflows/release.yml` and rejects known GitHub CLI release mutations,
tag creation/pushes, release/ref API mutations, and common third-party release
actions.

The regression suite proves both sides of the boundary: the current repository has
no second publication path, and a synthetic rogue workflow containing
`gh release edit ... --draft=false` is rejected.

The zero-production-import publication-gate audit was also migrated: its 64-case
preflight and 16,384-case asset matrices are retained as historical evidence, but
it no longer requires the retired workflow to exist. It now independently checks
that the legacy file is absent, no other workflow contains a known publication
mutation, and the protected mainline workflow orders signed review, governance,
owner authorization, and downloaded-asset verification before publication.

## Significance and limitations

This changes a concrete product-safety property: machine, governance, and owner
gates can no longer be bypassed through the known legacy dispatcher. Release
engineers and external auditors care because one protected mutation path is easier
to inspect and govern than two divergent implementations.

The scan is defense in depth, not a proof against arbitrary future code. A novel
action, script indirection, raw network request, compromised dependency, or
misconfigured GitHub permission could evade token-based detection. Branch
protection, protected-environment configuration, real reviewer independence,
governance/key custody, and owner intent remain external unresolved gates. Public
v0.2.0 release remains unauthorized.

## Reproduce

```bash
python scripts/check_release_contract.py
python -m pytest -q \
  tests/test_v020_publication_workflow.py \
  tests/test_mainline_release_publication.py
```
