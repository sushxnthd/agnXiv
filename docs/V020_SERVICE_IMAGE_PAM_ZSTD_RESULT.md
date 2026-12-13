# v0.2.0 service-image PAM and zstd repair result

## Result

The exact-head hosted repair passed without weakening the scanner.

- implementation commit: `f8e3e43d733972296bdd85b500c79e77eab33022`
- service-image run: `46212499292` (`service-image` run 1068)
- prior failing run: `46180751259` (`service-image` run 1066)
- scan policy retained: OS and library vulnerabilities, HIGH and CRITICAL,
  fixed findings enforced with exit code 1

The prior run reported five fixed HIGH findings: four Linux-PAM binary
packages affected by `CVE-2025-6020` and `libzstd1` affected by
`CVE-2026-124851`. The repaired image recorded:

| Package | Exact-head version | Frozen minimum |
|---|---|---|
| `libpam-modules` | `1.5.2-6+deb12u3` | `1.5.2-6+deb12u3` |
| `libpam-modules-bin` | `1.5.2-6+deb12u3` | `1.5.2-6+deb12u3` |
| `libpam-runtime` | `1.5.2-6+deb12u3` | `1.5.2-6+deb12u3` |
| `libpam0g` | `1.5.2-6+deb12u3` | `1.5.2-6+deb12u3` |
| `libzstd1` | `1.5.4+dfsg2-5+deb12u1` | `1.5.4+dfsg2-5+deb12u1` |

The same build retained the earlier floors: `apt=2.6.2`,
`libapt-pkg6.0=2.6.2`, and OpenSSL/`libssl3=3.0.22-1~deb12u2`.

Trivy reported zero Debian findings. The workflow then started the container,
received HTTP 200 from `/healthz`, and confirmed that `/readyz` remained
fail-closed with HTTP 503 under deliberately incomplete production
configuration.

## Release-candidate corroboration

Every exact-head hosted workflow triggered by the repair completed
successfully: tests, security audit, production gate, service image, external
benchmark, zero-manifest real paper, research-history preservation, and the
v0.2.0 release candidate.

Release-candidate run `46212499344` produced artifact
`agnxiv-v0.2.0-release-candidate` (artifact ID `15289804115`) with archive
SHA-256:

`b4e0c23763a9efd1b6174d4e6e0abba52b5953cf66e104efdf33beee74769d68`.

The downloaded archive matched that digest and contained exactly the wheel,
source archive, external audit, source-to-wheel parity record, and candidate
manifest. The manifest SHA-256 was
`504ace2d1cb78ab64a9f6d0697e820692a8b00a29b951d7903dcb07ee530ce03`
and bound commit `f8e3e43d733972296bdd85b500c79e77eab33022` to:

- a clean wheel install and passing dependency check;
- a ready execution environment;
- byte-identical checkout and sdist-rebuilt wheels, SHA-256
  `3c07219524344f4dd424ba05f4e2142bc9e7d8f4d487ea700f7cdd13c73fd59e`;
- completion of the pinned external-paper workflow; and
- the conservative `UNABLE_TO_VERIFY` verdict with `false_pass=false`.

The external audit SHA-256 was
`6b7130fd861d8929e6d3f3f61b5c6aaf1f334308cc7156d2f3cee15d600626fe`.

## Local verification

- targeted service-image tests: 2 passed;
- full repository suite: 348 passed;
- targeted Ruff check: passed;
- workflow YAML parse: passed.

Docker was unavailable on the local runner, so no local image pass is claimed;
the image evidence above comes from the identified GitHub-hosted run.

## Product consequence and boundary

This closes the final unchecked dependency/service-image item in the public CLI
release checklist at this exact commit. It does not create or authorize a
v0.2.0 tag, merge draft PR #50, publish to PyPI, claim a live hosted service,
or establish perpetual vulnerability freedom. Independent review and an
explicit manual publication decision remain required.
