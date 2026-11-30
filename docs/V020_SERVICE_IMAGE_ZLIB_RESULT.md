# v0.2.0 service-image zlib gate result

Date: 2026-11-30 UTC

Persistent branch: `hardening/scoped-environment-recovery`

Draft PR: #50

Frozen protocol: `61c658846ca503ccc0d491b24c0e09a6136caf99`

## Preserved negative

At exact branch head `32265aecfe9587659fcf0ed8d2519b515bbdf80d`,
15/17 hosted workflows passed. Service-image run `46337353010` and release run
`46337353007` failed under the unchanged Trivy policy because the image had
`zlib1g 1:1.2.13.dfsg-1`; `CVE-2026-85091` is fixed in
`1:1.2.13.dfsg-1+deb12u1`. The release publish job was skipped.

## Repair

The digest-pinned image now explicitly upgrades `zlib1g` and fails its build
unless `dpkg` reports at least the scanner's fixed version. The service-image
workflow records the exact package version. Trivy remains blocking for fixed
HIGH/CRITICAL OS and library findings; health and fail-closed readiness tests
remain after the scan.

## Local verification

- targeted service-image security tests passed;
- complete repository regression passed 389/389;
- targeted Ruff and workflow-YAML parsing passed;
- release-contract validation passed.

Docker is unavailable on this runner. Therefore no local image or scan pass is
claimed; exact-head hosted validation is the decisive gate.

## Claim boundary

This bounded repair targets one observed fixed Debian finding. It does not
establish perpetual vulnerability freedom, database correctness, a public
release, a merge, or a live deployment. Hosted results below must be recorded
without suppressing any new finding.

## Hosted result

Pending exact-head service-image and release workflows.
