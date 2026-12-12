# Frozen protocol: close the v0.2.0 zlib image gate

Date frozen: 2026-11-30 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Parent result: `32265aecfe9587659fcf0ed8d2519b515bbdf80d`

## Preserved hosted failure

Exact-head service-image run `46337353010` and release run `46337353007`
failed closed under the unchanged HIGH/CRITICAL Trivy policy. Both identified
one fixed HIGH Debian finding:

- `CVE-2026-85091` in `zlib1g`;
- installed version `1:1.2.13.dfsg-1`;
- first fixed version reported by the scanner
  `1:1.2.13.dfsg-1+deb12u1`.

The release publish job was skipped. This is dependency-drift evidence, not a
reason to suppress the CVE or weaken the scan.

## Frozen repair

1. Add `zlib1g` to the existing explicit Debian security-upgrade set.
2. Fail the image build unless `dpkg` reports a version greater than or equal
   to `1:1.2.13.dfsg-1+deb12u1`.
3. Record the exact hosted `zlib1g` version alongside the other security
   package versions.
4. Keep the digest-pinned base image and the existing Trivy policy unchanged:
   OS and library scanning, HIGH/CRITICAL severities, fixed findings enforced,
   exit code 1.
5. Preserve health and fail-closed readiness smoke tests after the scan.

## Success gate

- static tests require the package, exact floor, and unchanged scanner policy;
- complete local regression and targeted Ruff pass;
- exact-head hosted service-image and release workflows pass the unchanged
  scanner;
- the hosted image records `zlib1g>=1:1.2.13.dfsg-1+deb12u1`;
- no tag, release, merge, or deployment is created by this repair.

If the Debian repository cannot provide the frozen minimum or Trivy reports
another fixed HIGH/CRITICAL finding, the gate remains failed and the new
outcome is preserved. The protocol cannot be weakened after hosted outputs
are opened.

## Claim boundary

Passing this gate would close one exact-head dependency finding. It would not
establish perpetual vulnerability freedom, correctness of the Debian or Trivy
databases, secure administrator accounts, scientific correctness, a public
release, or a live deployment.
