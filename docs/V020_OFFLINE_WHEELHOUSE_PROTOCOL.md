# Frozen protocol: v0.2.0 offline CLI wheelhouse

Date frozen: 2026-12-03 UTC

Parent branch head: `34fdb081cbe54f31abcecf8a94f8292a1bbb2625`

## Release gate

The existing candidate workflow proves a clean install when the runner can
resolve dependencies from its package index.  The independent current-head
audit preserved a narrower negative result: the downloaded agnXiv wheel alone
cannot install in a network-restricted clean environment because it does not
contain `pydantic`, `typer`, or their transitive wheels.

This run tests whether one separately auditable release-candidate artifact can
close that exact gap for the hosted Linux x86_64 CPython 3.11 environment,
without publishing a tag or weakening the conservative scientific verdict.

## Frozen artifact contract

Build the agnXiv v0.2.0 wheel from the exact persistent branch head.  Resolve
only binary wheels under a new exact CLI constraint file.  The closed project
set is frozen as:

```text
agnxiv==0.2.0
annotated-doc==0.0.5
annotated-types==0.8.0
markdown-it-py==4.2.0
mdurl==0.1.2
pydantic==2.14.1
pydantic-core==2.50.1
Pygments==2.21.0
pypdf==6.21.4
rich==15.0.0
shellingham==1.5.4
typer==0.27.3
typing-extensions==4.16.0
typing-inspection==0.4.4
```

The wheelhouse archive must contain exactly one wheel for every frozen
project, the exact constraint file, a standalone installer, and a manifest.
The manifest must bind the candidate commit, Python implementation/version,
platform, every filename, byte size, and SHA-256 digest.  Archive members must
be unique regular safe paths with deterministic ordering and metadata.

## Offline acceptance

After the archive is built, create a fresh virtual environment and install
with both `--no-index` and `--find-links`.  The standalone installer must:

1. verify the closed archive and every manifest binding before extraction;
2. refuse path traversal, duplicate names, extra/missing projects, sdists,
   malformed digests, an unexpected candidate commit, or ABI/platform
   incompatibility;
3. install `agnxiv[pdf]==0.2.0` without network resolution;
4. pass `pip check`;
5. expose version `0.2.0` and a working `agnxiv --help`; and
6. preserve `agnxiv doctor` output without relabelling unsupported runtime
   capabilities as ready.

The hosted workflow must upload the archive, installer, build manifest, and
offline-install result as a third candidate artifact.  Existing candidate and
independent-review artifacts remain unchanged in role.

## Falsification

The gate fails if resolution requires an sdist, the wheel project set changes,
any archive or manifest invariant fails, a clean installation attempts an
index connection, dependency checking fails, the CLI cannot start, or an
adversarial mutation is accepted.  Negative outcomes are retained without
retuning the frozen versions.

## Claim boundary

Passing proves a self-contained offline install only for the recorded hosted
Linux x86_64 CPython 3.11 compatibility target.  It does not prove Windows,
macOS, another architecture or Python ABI, public release availability,
deployment, human security review, or authorization to publish v0.2.0.
