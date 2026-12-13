# v0.2.0 current-head byte-audit result

Date: 2026-12-03 UTC

Frozen protocol commit: `0a5d3b28dd2b2b67f893ad566ca46deab82ef6d9`

Target source head: `5f05da77681dd14c26879d792360454148a0f551`

Target workflow run: `47062902814`

All 17 pull-request workflows for the target source head completed
successfully, with zero failures and zero nonterminal runs.

## Bounded result

The exact candidate and independent-review archives are now retrievable.  The
byte audit passed, while the broader independent-consumer protocol remains
incomplete because this restricted runner has no offline dependency wheels.

The outcomes are deliberately separated:

- **artifact transport: passed**;
- **independent byte audit: passed**;
- **hosted clean install at the target run: passed**;
- **new independent dependency-complete install: incomplete**; and
- **release authorization: false**.

No earlier artifact or local rebuild was substituted.

## Exact artifact bindings

| artifact | GitHub ID | bytes | SHA-256 |
|---|---:|---:|---|
| release candidate | `15698539945` | 1,727,450 | `d3ba722832f5fe31352cc62b3213c674c183fafacec58776b2ae651c0750955f` |
| independent review | `15698203547` | 1,729,204 | `1a78542c4087bb7dc12040296406a9425e632e0749fb42baba5c01f98bc503c0` |

Both downloaded SHA-256 values exactly match GitHub's artifact metadata.

## Independent byte checks

- archive paths are relative, unique, and have unique basenames;
- the exact candidate and review member sets match;
- candidate identity, manifest, parity, external audit, review, independent
  review, and stress records bind source head `5f05da7`;
- every manifest size and digest matches the downloaded bytes;
- all 43 wheel and sdist Python modules are byte-identical;
- the review bundle matches the candidate artifacts byte-for-byte;
- the real-paper identity remains pinned to arXiv `2604.15702v2`, manuscript
  SHA-256 `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`,
  and repository commit `2f83d0fa506e7af2b72ca191b65ce42e07c9e185`;
- observations `0.504` versus `0.51` and `0.67` versus `0.68` remain
  conservatively `UNABLE_TO_VERIFY`; and
- the stress report contains 192 attacks, zero false passes, 32 controls, and
  zero false rejects.

Normal and optimized Python produced byte-identical audit JSON.

Key inner digests:

- wheel: `f7b7bb9517c70c5c1462bf2eaa022328849a630b9f90127807cf0b944dbcdbf9`;
- sdist: `015b55edbafb42fcd59e3ee2009cd040f2232005384d8be90e21364cc1ff1de4`;
- review bundle: `2893c73c66ef182e81e47e392976390b161b813cb64c3ea6b672484684c8fa29`;
- bounded result JSON: `780ca13931db79a7bd3d1f5e86d7791656614f29af3e58f94ae979d1e02d720f`.

## Preserved implementation defect

The first auditor attempt failed because the new generic auditor incorrectly
required the release manifest to contain its own digest.  Such a self-digest
is impossible.  The correction excludes only the manifest itself from its
artifact table while continuing to inspect the manifest bytes and every
artifact it binds.  No frozen archive, expected source head, scientific
observation, verdict, or stress result changed.

A regression now fixes the exact manifest artifact set.  The corrected
auditor uses explicit exceptions and contains no optimizable `assert`.

## Independent install limitation

The target hosted job completed its clean-wheel-install step successfully.
In this restricted consumer environment, the wheel itself installed, but the
isolated environment had no cached or network-accessible `pydantic` and
`typer` dependency wheels.  Consequently `pip check` failed and the CLI could
not import `typer`.  This is recorded as **incomplete**, not as a package or
CLI pass and not as evidence that the wheel is broken.

## Product consequence

The earlier artifact-transport blocker is no longer valid for target head
`5f05da7`: an independent consumer can retrieve and examine the exact bytes.
The audit does not authorize publication.  Independent human review remains
pending, and a dependency-complete independent install should be repeated in
an environment with the pinned dependency wheelhouse.

No merge, tag, registry publication, GitHub release, deployment, or live
service is claimed.
