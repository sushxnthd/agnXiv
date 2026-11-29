# Historical environment gate reliability falsification — 2026-11-29

**Status:** preserved negative result; repair pending exact-head hosted validation  
**Failed CI run:** `46254312181`  
**Failed commit:** `dbe0bdf1aeca76db606b9ea7e83f0c89485a6fea`  
**Artifact SHA-256:** `9b27de0803ef6254ebaefec9b6dfd6cc0920fbe1048ae8173740f43ad3529c9a`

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
   original passing run, eliminating mutable-tag drift; and
2. fixes a double-escaped Python-version regex that silently ignored explicit
   README runtime requirements; and
3. raises the per-environment construction budget from 180 to 600 seconds so
   a slow dependency download/build is not misclassified as incompatibility.

The repaired report schema records the complete runtime manifest and timeout.
This rerun is a reliability regression check on a now-observed slice, not a
new prospective scientific holdout. A passing rerun may restore the release
gate, but cannot be presented as new independent validation.

## Remaining limitation

Container digests and repository commits are now immutable, but dependency
registries remain external. Floating project requirements can still resolve
differently or disappear. Evidence from such environments remains
reconstructed/floating and must not be promoted to publication-era fidelity.
