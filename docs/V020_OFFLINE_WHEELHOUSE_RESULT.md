# v0.2.0 offline wheelhouse: bounded local result

Date: 2026-12-03 UTC

Protocol commit: `62f1a69cb928b068a5527b54993436ea61b14d27`

## Result

The frozen 14-project dependency closure plus the agnXiv v0.2.0 wheel was
resolved using binary wheels only and packed into a deterministic, closed
wheelhouse.  A clean local CPython 3.12 Linux x86_64 environment installed
`agnxiv[pdf]==0.2.0` from that archive with both `--no-index` and
`--find-links`.

The following checks passed:

- exact project/version closure and one wheel per project;
- safe, unique archive paths and commit/runtime/size/SHA-256 bindings;
- offline package installation with no package index;
- `pip check`;
- installed version `0.2.0`;
- `agnxiv --help`;
- two independent builds were byte-identical; and
- 192 deterministic adversarial mutations across six families produced zero
  false passes.

The local archive SHA-256 was
`815b524275e3f92db7e80fbd9b31151818227573aad6b8d3d776f2f5440f93cc`.
All 421 repository tests passed after the implementation.

## Preserved negative result

`agnxiv doctor` returned exit code 2 and `ready: false` because this local
runner had no Docker CLI or daemon.  Git and PDF support were ready.  The
installer records this refusal verbatim and does not convert it into a pass.
This result therefore closes the offline *CLI installation* gap only; it does
not prove that sandboxed execution is available on an arbitrary consumer
host.

## Exact-head hosted gate

The release-candidate workflow now builds a third retained artifact containing
the wheelhouse archive, standalone verifier/installer, external manifest,
offline-install result, and mutation-stress result.  The workflow binds those
files to the exact PR head and runs on hosted Linux x86_64 CPython 3.11.

At the time this document was committed, the new exact-head hosted run had not
yet executed.  The CPython 3.11 hosted claim remains pending until GitHub
Actions completes and its artifact bytes are audited.  No tag, release,
deployment, merge, or security approval is implied.
