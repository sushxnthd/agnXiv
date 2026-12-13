# v0.2.0 release-authorization chain protocol

Status: prospectively frozen before implementation and stress execution on 2026-12-11 UTC.

## Launch-critical question

Can the exact output of the installed signed-review verifier be transformed into an
owner-authorizable decision only by a separately anchored, machine-verifiable
governance assertion, and can the real publication workflow enforce the complete
chain before it creates a tag or draft release?

The pre-registered negative is already observable in the current implementation:
`verify-signed-review-receipt` always retains the blockers
`reviewer_registry_commitment_governance_not_established` and
`reviewer_real_world_independence_not_established`, while
`verify-owner-release-authorization` accepts only the sole blocker
`explicit_owner_release_authorization_required`. The owner tests construct that
sanitized intermediate decision directly rather than consuming the signed-review
verifier's output. The release workflow invokes neither verifier. Therefore the
three gates are not presently composable and are not publication controls.

## Frozen mechanism

Add one explicit transition, `verify-review-governance-authorization`, between the
signed-review and owner gates. It must:

1. consume an exact schema-2 signed-review decision without mutating it;
2. require an Ed25519 governance authorization whose public key identifier and
   governance identity are supplied from independent protected workflow settings;
3. bind the candidate commit, reviewer-registry digest, reviewer identity and key,
   the exact signed-review-decision digest, release version/tag/action, and a bounded
   UTC validity window;
4. require the review to be approved and the exact unresolved blocker set emitted by
   the signed-review verifier;
5. emit a closed schema-3 governed-review decision retaining only
   `explicit_owner_release_authorization_required` and binding the governance
   authorization digest, identity, and key; and
6. never assert that reviewer independence or governance quality has been proven.

The owner verifier must accept only schema 3 and bind the exact governed decision.
The publication job must reconstruct all review, registry, governance, and owner
inputs from protected environment secrets/settings; execute all three installed CLI
verifiers; assert the current candidate/tag and `release_authorized=true`; and do so
before any tag or draft-release mutation. Missing inputs must fail closed.

## Frozen falsification matrix

The stress corpus will include at least 12 attack families with at least 32 cases per
family: direct ungoverned review to the owner gate; blocker deletion; coherent
governance-key substitution; expected-key substitution; governance-identity
substitution; candidate substitution; review-decision-digest substitution;
reviewer-registry substitution; reviewer identity/key substitution; release-contract
substitution; expired/future authorization; and signature/body mutation. Valid
controls must exercise the early and late edges of the authorization window.

Pass requires zero attack acceptances, zero valid-control refusals, exact agreement
with a checker that imports no production package, a test that runs the actual
signed-review output through both later gates, clean-wheel CLI parity, and a static
release-workflow test proving the complete chain precedes the first publication
mutation. All failures and the original non-composability result are retained.

## Claim boundary and stopping rule

Passing shows only deterministic cryptographic composition and workflow placement
under separately supplied trust anchors. It does not establish real reviewer
independence, sound governance, secure key custody, owner intent, operational secret
configuration, or any real authorization to publish. No tag, release, merge, or
external deployment is authorized by this experiment.

If any attack passes, any control fails, the installed CLI diverges, or publication
can occur before the chain, the gate fails and publication remains blocked. After two
substantive unsuccessful reformulations, change the experiment; after three, kill or
reformulate this kernel under the standing program rules.
