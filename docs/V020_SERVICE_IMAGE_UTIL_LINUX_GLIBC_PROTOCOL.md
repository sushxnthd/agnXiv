# v0.2.0 service-image util-linux/glibc repair protocol

Status: frozen after preserving the exact-head failure and before changing the
image.

## Preserved failure

On 2026-12-10 UTC, exact-head service-image run `48504440020`, job
`149006597137`, built successfully and then failed the unchanged blocking Trivy
gate with 10 HIGH findings and zero CRITICAL findings.

- Eight installed util-linux-family packages at `2.38.1-5+deb12u3` were affected
  by `CVE-2026-53613`; Trivy reported `2.38.1-5+deb12u4` as fixed.
- `libc-bin` and `libc6` at `2.36-9+deb12u14` were affected by
  `CVE-2026-136270`; Trivy reported `2.36-9+deb12u15` as fixed.

The scanner exited 1 and all service smoke tests after it were skipped. This is
a release blocker, not a flaky pass.

## Frozen repair

Keep the digest-pinned base image and unchanged Trivy policy. Add all ten
affected binary packages to the existing `--only-upgrade` transaction and add
explicit `dpkg --compare-versions` floors at the scanner-reported fixed
versions. Record all ten exact versions in the hosted workflow. Extend the
static regression to require package presence, floor checks, and unchanged
HIGH/CRITICAL scan enforcement.

## Success gate

The repair is successful only if a new exact-head hosted service-image run:

1. installs every affected package at or above the frozen floor;
2. reports zero HIGH and zero CRITICAL findings without a VEX, ignore rule,
   severity reduction, or disabled OS/library scan;
3. passes health and fail-closed readiness smoke tests; and
4. retains the pull request as open, draft, and unmerged.

Until then, the repair is only a proposed blocker fix. It does not authorize a
merge, tag, release, publication, or deployment.
