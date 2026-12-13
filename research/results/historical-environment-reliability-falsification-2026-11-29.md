# Historical environment gate reliability falsification — 2026-11-29

**Status:** negative result preserved; bounded repair independently validated  
**Failed CI run:** `46254312181`  
**Failed commit:** `dbe0bdf1aeca76db606b9ea7e83f0c89485a6fea`  
**Failed artifact SHA-256:** `9b27de0803ef6254ebaefec9b6dfd6cc0920fbe1048ae8173740f43ad3529c9a`  
**Repair commit:** `aaa58176cbee6692e81466dd651f05a26cc39f16`  
**Passing CI run:** `46264095869`  
**Passing artifact SHA-256:** `5db20e71c5ce2524a4ac7a74158e2027746ab20e70fdfe37d691459f594122d3`

## Result

The frozen SciCoQA slice retained dependency-source classification accuracy:
30/31, or 96.77%, above the 95% gate. Dependency-only environment
construction fell from the October result of 7/8 to 5/8, below the unchanged
6/8 release threshold.

The three failed repositories were:

- `JoshParkSJ/eeg-wgan@ea5bbb0b89d065c5c60853738142da66afb26398`:
  package build incompatibility across the approved Python range;
- `Lemon-cmd/energy-transformer-torch@92c832bf80fa7379a3d660a8213e1036c97c283d`:
  Python 3.9 dependency construction exceeded the 180-second cap;
- `orobix/fwdgrad@300af55420592916637a3e131a12a2a685ae8433`:
  Python 3.9 dependency construction exceeded the 180-second cap.

The latter two repositories passed on Python 3.9 in CI run `39225677632`.
Both runs pulled the identical Python 3.9 manifest digest,
`sha256:2d97f6910b16bd338d3060f261f53f144965f755599aab1acda1e13cf1731b1b`.
The observed regression therefore falsifies reliability of the 180-second
construction budget; it does not establish dependency incompatibility.

## Bounded repair

The held-out repositories, ordering seed, exclusions, classification
threshold, and 6/8 construction threshold remain unchanged. The repair:

1. binds every approved Python runtime to the manifest digest recorded by the
   original passing run, eliminating mutable-tag drift;
2. fixes a double-escaped Python-version regex that silently ignored explicit
   README runtime requirements; and
3. raises the per-environment construction budget from 180 to 600 seconds so
   a slow dependency download/build is not misclassified as incompatibility.

The repaired report schema records the complete runtime manifest and timeout.
This rerun is a reliability regression check on a now-observed slice, not a
new prospective scientific holdout.

## Independent hosted result

At the exact repair commit, all 17 hosted workflows passed. Scientific
validation run `46264095869` reproduced the original bounded result under
schema `agnxiv.historical-environment-validation/2`:

| Metric | Repaired result | Unchanged gate |
| --- | ---: | ---: |
| Dependency-source cases | 31 | >= 20 |
| Classification accuracy | 30/31 = 96.77% | >= 95% |
| Dependency-only builds | 7/8 = 87.5% | >= 75% |
| Runtime manifest | seven digest-bound images | all immutable |
| Per-build timeout | 600 seconds | recorded |
| Gate | PASS | PASS |

The two time-limited regressions again succeeded on the digest-bound Python
3.9 runtime. The persistent `eeg-wgan` incompatibility remains preserved as
the single bounded negative case. This restores the release gate's operational
status; it does not create a new independent scientific holdout.

## Remaining limitation

Container digests and repository commits are now immutable, but dependency
registries remain external. Floating project requirements can still resolve
differently or disappear. Evidence from such environments remains
reconstructed/floating and must not be promoted to publication-era fidelity.
