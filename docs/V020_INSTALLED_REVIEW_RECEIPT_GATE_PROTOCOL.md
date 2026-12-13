# Protocol: installed independent-review receipt gate

Date frozen: 2026-12-10 UTC

Status: frozen before implementation or evaluation.

## Question

Can an external reviewer validate the exact v0.2.0 security-review handoff and
export a durable fail-closed decision using only the installed `agnxiv` CLI,
without a source checkout and without giving the receipt authority to publish?

The existing verifier is a repository script. That is independently auditable,
but it is not part of the installable product surface promised to a reviewer.
This experiment closes that distribution gap without weakening the existing
receipt contract.

## Frozen product contract

Add one stable command:

```text
agnxiv verify-review-receipt HANDOFF RECEIPT --output DECISION
```

It must:

1. implement the existing closed handoff and receipt schemas exactly;
2. refuse to overwrite an existing decision file;
3. write the decision atomically;
4. return exit code 0 only for a structurally accepted receipt;
5. return a nonzero exit for malformed, mismatched, or unauthorized input;
6. never emit `release_authorized=true`; and
7. require no Docker daemon, network, optional dependency, or source checkout.

The repository script may delegate to the packaged verifier, but the existing
zero-primary-import checker must remain independent.

## Frozen evaluation

- Re-evaluate all 1,024 frozen adversarial receipts and both valid controls.
- Require exact classification parity with the prior verifier, zero false
  passes, zero false rejects, and no independent-checker disagreements.
- Exercise accepted, rejected, missing-file, malformed-JSON, and overwrite
  refusal paths through the Typer CLI.
- Build the wheel, install it into a clean virtual environment, run the command
  with no repository import path, and require byte-identical output to the
  source-tree command on a valid control.
- Preserve the installed-wheel command transcript, wheel SHA-256, output
  SHA-256, and an independent audit artifact.

## Falsification and claim boundary

Any changed corpus classification, accepted mutation, rejected valid control,
overwrite, partial decision file, optional-runtime dependency, or
`release_authorized=true` falsifies the gate.

Passing establishes only an installable deterministic receipt boundary. It is
not a human security review, does not authenticate reviewer identity or
independence, does not establish vulnerability absence, and does not authorize
merge, tagging, package publication, or deployment. PR #50 remains draft and
unmerged, and public v0.2.0 publication remains an explicit owner action.
