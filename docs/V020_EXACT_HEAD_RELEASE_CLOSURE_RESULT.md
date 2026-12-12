# v0.2.0 exact-head release closure

Date: 2026-12-12 UTC

Candidate: `aa57bc4c4aa05ee2c0c7433c55c1ed648c94fbc3`

Status: **the current secure head is machine-release-ready but not release-authorized**.

## Exact result

The previous final machine-readiness packet bound an older candidate. The
current head subsequently added the composable review/governance/owner chain,
removed a legacy publication bypass, and repaired the historical workflow
audit. This run downloaded all three unexpired current-head artifacts and
reconstructed the release decision from their exact bytes.

```text
machine_release_ready = true
release_authorized = false
public v0.2.0 tag = absent
```

Publication remains blocked by exactly these real-world inputs:

1. independent human security review;
2. a real separately managed governance authorization; and
3. a real separately managed owner release authorization.

No fixture, synthetic receipt, environment approval, or green workflow is
treated as satisfying any of those gates.

## Hosted closure

- PR #50 was observed open, draft, and unmerged.
- All 17 expected workflows completed successfully at the exact branch head.
- The release-authorization chain commit, bypass-removal commit, and durable
  chain-evidence commit are all ancestors of the candidate.
- `v0.2.0` was absent from the remote tag namespace.

| Artifact | ID | GitHub/downloaded SHA-256 |
|---|---:|---|
| release candidate | `16632315150` | `9b0e344a49c135c689bc4ff6782ccd48ecb3abe8a1e9e81402238c876db5f613` |
| independent review | `16631991037` | `59509f03c38257c9d33f95764bdc4c86cc94bd44de9b94f13e594a43cdd7dec7` |
| offline wheelhouse | `16631314204` | `92044b7cbfe933dfad8249a106fca8a585e3bdc06dbf166ca4bfff8e263c3010` |

Each downloaded ZIP matched GitHub's declared digest.

## Independent byte audit

The deterministic five-file review bundle had SHA-256
`4c033464d252d83134f25777f0f15cafd1cd2295b33e079c08b281a6a5aa6b75`.
Two implementations independently reconstructed it:

- exact candidate commit and version `0.2.0`;
- 44/44 wheel Python modules equal to 44/44 sdist modules;
- exact pinned external repository and manuscript identities;
- completed execution with `false_pass=false`;
- final conservative `UNABLE_TO_VERIFY`;
- 192 attack cases, zero false passes; and
- 32/32 valid controls accepted.

The fresh primary result SHA-256 is
`2b337622c57c6f5572618789b42c39adf97d5449c62de2e8f292f887963ca6d0`;
the zero-production-import result is
`4cab577e70c123901748c8d2a6650573dcd9302c04a26e5410c9fcf2c707b97a`;
and the fresh stress result is
`7e954fa4b9795f121cb2ff4a7149ee85837734f9737a9f20070675a32f5badd0`.

The closed CPython 3.11/Linux/x86_64 wheelhouse verified byte-for-byte. Its
hosted `--no-index` install succeeded, `pip check` passed, version `0.2.0` was
reported, and `agnxiv doctor` returned `ready=true`. This review runner uses
CPython 3.12 and therefore cannot replay the CPython 3.11-specific
`pydantic_core` wheel; that incompatible local runtime was recorded as not
applicable, not relabelled as an install pass.

## Independent decision audit

A second checker imports no primary code and reconstructs the complete closure
decision. It rejected 30/30 mutations across candidate/PR/tag identity,
security lineage, workflow closure, artifact bytes, package parity, unsafe
verdicts, offline installation, and invented human authorizations. It agrees
that the machine gate is closed and release authorization remains false.

| Durable file | SHA-256 |
|---|---|
| `input.json` | `345751d93428e49381a87aeb81fc65f2cc95a6ffe036cd29ca5347901b757f41` |
| `decision.json` | `fe2fa479255989b63929f842dcb08cfc2ed10d1d5c6670d71ee2cb8e27596799` |
| `audit.json` | `a100a00fbefdc7a6e93a97dc794cbd6bd781f8fb668845345054686b562a8acd` |

## Product consequence

The technical launch work is now tied to the actual secure branch head rather
than inherited older evidence. Additional self-generated mutation matrices,
format changes, or CI reruns would not close the remaining gates. The next
legitimate release action is external: deliver the bound handoff to a real
independent reviewer, preserve the signed findings, then obtain separately
managed governance and owner authorization. Publication must remain blocked
until those exact records pass the protected workflow.

## Limitations

- This is an exact-byte audit of one Linux/CPython 3.11 candidate, not a claim
  about other operating systems, architectures, or Python ABIs.
- The external example ends in conservative abstention; it does not establish
  broad verification coverage or scientific truth.
- Workflow success does not establish reviewer competence, key custody,
  governance honesty, owner intent, deployment, adoption, or operational SLOs.
- No merge, tag, GitHub Release, PyPI publication, or live deployment occurred.

