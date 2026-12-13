# v0.2.0 post-repair head closure

Date: 2026-12-13 UTC

Audited tooling-lineage head:
`076a43b3d3391425718e11e054e66f2bc57e222e`

Frozen protocol commit:
`cf4ffd198731704c5d57a1e61c3f93a7f68d5466`

Status: **the repaired head reproduces the prior machine closure, but release
authorization remains false**.

## Exact result

The one-line Ruff repair after candidate `aa57bc4` changed the persistent
branch head.  The prior exact-byte decision therefore could not be inherited
without checking the newly emitted artifacts.  The prospective audit downloaded
all three unexpired artifacts from the 17/17-green `076a43b` workflow set and
reconstructed the evidence from their exact bytes.

```text
machine_release_ready = true
release_authorized = false
final scientific verdict = UNABLE_TO_VERIFY
public v0.2.0 tag = absent
```

This statement is about the audited historical head.  The protocol and result
commits are later tooling-lineage commits and are not silently relabelled as
release candidates.

## Downloaded artifact closure

| Artifact | ID | GitHub and downloaded SHA-256 |
|---|---:|---|
| release candidate | `16642445096` | `09c15e7d206af1b90ca138f6c8193aef5b00cfcd2e9fa35fa3f12df17ecfc50f` |
| independent review | `16642355571` | `5e0150fca078705841cbd9ae61e3acee1a318b9a010b21f1b63e7c86662103dd` |
| offline wheelhouse | `16641044928` | `e4943d501f30ebcc40f1912097b1a1c0c14137114dc40296d612ed056de4f03b` |

Every downloaded ZIP matched GitHub's declared digest.

## Independent reconstruction

The deterministic five-file review bundle had SHA-256
`fa13c158eaf773d76038929b59a29f58adc0952125a740dec7bdca0bbdffee38`.
Fresh primary and zero-production-import implementations agreed on:

- exact candidate commit and version `0.2.0`;
- 44/44 wheel modules byte-equal to 44/44 sdist modules;
- exact pinned external repository and manuscript identities;
- completed, integrity-preserving execution;
- conservative final `UNABLE_TO_VERIFY`; and
- 192 adversarial cases with zero false passes and 32/32 valid controls.

The regenerated primary, independent, and stress outputs were byte-identical
to the hosted review records.  Their SHA-256 values are respectively
`f9c21cd3dbdb32b4808f87bb4678e73277620dd9f9f7010226ba7a7b1a4d727a`,
`b7cf2f879aeb5a0ad0ccbf1d4408864cf1e720e904f7060a8310980ed0064c80`,
and `7e3880fcd48ea094a9cfbac45706563d4c9ebfe5182116baa4db8776507914c9`.

The closed CPython 3.11/Linux/x86_64 wheelhouse bound the same commit.  Its
inner archive SHA-256 was
`c5997d20edd7579005a77ce8e75de5df2f4b859b0d6316d443fb407c438af9fc`;
the hosted `--no-index` install, `pip check`, installed version, CLI help, and
doctor checks all passed.  Its 192-case stress record had zero false passes.

## Independent decision audit

A separate checker imports no primary decision code and contains no optimizable
assertions.  It matched the primary decision and rejected 30/30 mutations to
candidate/PR/tag identity, security lineage, workflow closure, artifact bytes,
package parity, scientific verdict, offline installation, and invented human
authorizations.

| Durable record | SHA-256 |
|---|---|
| `input.json` | `8ab1ad0a4c66272a7b11dab8acb33935645afea0a9939fde979363d5b46c7e52` |
| `decision.json` | `4587a0362621f681caecf16051e72024de8fa14685f72125850c9ffa08d93782` |
| `audit.json` | `5155b772dbd99412b9b052615c7efab8f1a9c24cbd1bc0262fac5cab63d846a6` |

## Consequence and boundary

The formatting repair did not change the candidate's packaged Python bytes,
external scientific outcome, or offline installation result.  This closes the
specific post-repair evidence gap and falsifies the rival explanation that a
green workflow set alone was being treated as sufficient.

Publication is still blocked by exactly three external actors: independent
human security review, separately managed governance authorization, and
separately managed owner authorization.  No fixture or automated audit
satisfies them.  This result creates no merge, tag, release, package
publication, submission, or deployment.
