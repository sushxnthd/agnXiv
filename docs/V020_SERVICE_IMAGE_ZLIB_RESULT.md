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

The pull-request workflows associated with branch head
`52ac37aab7570e4ef51db4c8252e02dc354ed27a` completed successfully on the
synthetic merge checkout `ca8fafafdfa2d6a15530aacd5f2e3aee890251cd`:

- service-image run `46359132101`, job `141650040218`, succeeded;
- the image recorded `zlib1g=1:1.2.13.dfsg-1+deb12u1`;
- the unchanged blocking Trivy gate reported the scanned OS and Python
  components clean, with no detected security findings;
- the live container returned HTTP 200 from `/healthz`, and the fail-closed
  readiness check passed;
- protected release run `46359132032` completed its plan and build jobs;
- that release build independently rebuilt the service image, installed the
  same fixed zlib package, passed the same blocking scan, created five closed
  release files, and preserved artifact `15349463015` (1,682,000 bytes);
- publication was skipped, as required for a pull-request event.

All 17 workflows associated with the branch head succeeded. This closes the
observed zlib release-candidate gate without weakening the scanner. It is
hosted evidence for the tested pull-request merge state, not a claim that the
branch was merged, tagged, published, or deployed. The public v0.2.0 release
still requires explicit review and the protected mainline release path.
