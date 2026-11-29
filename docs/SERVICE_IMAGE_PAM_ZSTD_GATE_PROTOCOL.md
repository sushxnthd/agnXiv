# Protocol: close the v0.2.0 Linux-PAM and zstd image gate

## Frozen observation

At commit `63ee540975aaa38058968c2bb8c6b1f391fa874d`, hosted service-image run
`46180751259` built successfully but the unchanged blocking Trivy policy found
five HIGH package findings and stopped before smoke testing:

- `CVE-2025-6020` in `libpam-modules`, `libpam-modules-bin`,
  `libpam-runtime`, and `libpam0g`; installed `1.5.2-6+deb12u2`, first fixed
  version reported by Trivy `1.5.2-6+deb12u3`;
- `CVE-2026-124851` in `libzstd1`; installed `1.5.4+dfsg2-5`, first fixed
  version reported by Trivy `1.5.4+dfsg2-5+deb12u1`.

The run reported `5 HIGH / 0 CRITICAL`. This failure is preserved as launch
evidence rather than ignored or allowlisted.

## Frozen repair

Keep the digest-pinned base image and the existing scan policy. Extend the
fail-closed Debian upgrade layer to install all five affected binary packages
and assert their versions meet the first fixed floors above. Extend the hosted
package-version record and repository regression test to cover those exact
packages and floors.

Do not change Trivy severity, `ignore-unfixed`, vulnerability type, exit code,
or add an ignore rule.

## Acceptance criteria

The repair passes only if:

1. the Dockerfile explicitly upgrades all four Linux-PAM packages and
   `libzstd1`;
2. `dpkg --compare-versions` fails the image build below each reported fixed
   floor;
3. the hosted workflow records the resulting package versions;
4. the repository regression test rejects removal of a package or floor;
5. the full local test suite and Ruff pass; and
6. the exact-head hosted `service-image` workflow passes its unchanged Trivy
   HIGH/CRITICAL gate and proceeds through the health/readiness smoke tests.

If the Debian mirror cannot supply the floors, preserve the failed build. If a
new fixed HIGH/CRITICAL finding appears, record it as the next blocker rather
than weakening the scanner.

## Claim boundary

A pass closes this exact hosted image gate at one commit and scan-database
state. It does not establish future vulnerability freedom, a live deployment,
external security review, or authorization to publish v0.2.0.
