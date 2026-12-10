# v0.2.0 service-image util-linux/glibc blocker repair

Date: 2026-12-10 UTC

## Preserved negative result

Exact-head service-image run `48504440020` built candidate head
`98d0a8a1c7b66a7ac85b7cacea71b908f53eb4fb` successfully, then failed the
unchanged blocking Trivy gate. The scan reported 10 HIGH findings:

- eight util-linux-family binary packages affected by `CVE-2026-53613`, all at
  `2.38.1-5+deb12u3`, with `2.38.1-5+deb12u4` reported as fixed; and
- `libc-bin` plus `libc6` affected by `CVE-2026-136270`, both at
  `2.36-9+deb12u14`, with `2.36-9+deb12u15` reported as fixed.

The scanner exited 1. Health and readiness smoke tests were correctly skipped.
The failure is preserved in job `149006597137` and was not suppressed,
reclassified, or waived.

## Repair

The digest-pinned base remains unchanged. The existing security upgrade
transaction now explicitly upgrades all ten affected packages and fails the
image build unless each reaches the scanner-reported fixed floor. The hosted
workflow records all ten versions before scanning, and the static regression
requires the package list and all floor checks while preserving:

- Trivy exit code 1;
- `CRITICAL,HIGH` severity;
- OS and library scanning; and
- no ignore rule for fixed findings.

Local targeted tests pass. Exact-head hosted image build, scan, and smoke tests
remain the decisive gate; this document must not be relabelled as a hosted pass
until that run succeeds.

No merge, tag, release, publication, or deployment is authorized. Independent
human security review and explicit owner release authorization remain pending.
