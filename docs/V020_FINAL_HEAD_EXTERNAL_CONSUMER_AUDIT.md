# v0.2.0 exact-final-head external consumer audit

Date: 2026-12-03 UTC  
Candidate branch: `hardening/scoped-environment-recovery`  
Draft PR: #50  
Audited commit: `e745c7d4014dbe3af919d9796b9ebc6f368505bc`

## Result

An independent clean consumer environment installed and audited the exact final-head
v0.2.0 candidate and review artifacts. The audit passed. This closes the
machine-checkable external-consumer gate for this exact candidate; it does not
authorize publication.

| Check | Result |
|---|---|
| Candidate artifact | ID `15665703926`; SHA-256 `072495947ea8ae37c051baec63eb001e722a7d5cc4ef3c00ed8bb0f67f7057c7` |
| Independent-review artifact | ID `15667337936`; SHA-256 `3b64e5ed442747adf36bafa38a02a1d55056a1bcfe26798cde98b046ce2d7b36` |
| Wheel | clean-installed `agnxiv==0.2.0`; `pip check` and CLI help passed; SHA-256 `f7b7bb9517c70c5c1462bf2eaa022328849a630b9f90127807cf0b944dbcdbf9` |
| Sdist | safe archive; SHA-256 `3c013ee7c597765d5c830c579cab712e32f263ba6181d109241d6221b2fd6d06` |
| Source parity | all 43 Python modules matched byte-for-byte between wheel and sdist |
| Review-bundle binding | the closed five-file bundle matched candidate bytes exactly; SHA-256 `36f7602d8804ba28c5b5fd910eef40b65982d12ed4ba83526654eca3cfaf259e` |
| Conservative verdicts | independently recovered `0.51` vs `0.504` and `0.68` vs `0.67`; both remained `UNABLE_TO_VERIFY` |
| Adversarial stress | 0/192 false passes; 32/32 valid controls accepted |
| Missing local prerequisites | `agnxiv doctor` exited nonzero and reported not ready when Docker and the PDF extra were absent |

The candidate identity record binds the checked-out and PR-head commit to
`e745c7d4014dbe3af919d9796b9ebc6f368505bc`; it separately records GitHub's
synthetic pull-request merge SHA. The release manifest records
`published_release=false`.

## External example reconstructed

The checker traversed the hosted audit without importing agnXiv production code
and independently required:

- arXiv identity `2604.15702v2` and manuscript SHA-256
  `f60c57f5c39453638b82b8eb1317db6b9e92d440ddf4b06eaab0a6f3a08605a7`;
- repository commit `2f83d0fa506e7af2b72ca191b65ce42e07c9e185` with a clean tree;
- zero execution return code and unchanged source/artifacts;
- explicit-regex observations; and
- conservative `UNABLE_TO_VERIFY` records whose rationales preserve the violated
  comparisons instead of converting them to positive verification.

## Reproduction

Download the exact candidate and independent-review ZIP artifacts from release-
candidate workflow run `46994815676`, create a clean virtual environment, install
the wheel with its dependencies, and run:

```bash
python scripts/audit_v020_final_head_external_consumer.py \
  candidate.zip review.zip \
  --output final-consumer-audit.json
```

The checker validates both outer archive digests and closed member sets before
reading any evidence. Its SHA-256 is
`655db9786e9cb5bb6c7bf310173cbb3f2c078baf3edb6cff6dcd4d64ae8b1633`.
The committed result SHA-256 is
`3958ffad58510be3921ba54a0d98823142325f08cb2e175da62714fdaa5d349e`.

## Boundaries

This is a post-hoc independent audit of already-produced exact-head artifacts,
not a prospective scientific experiment and not an independent human security
review. The hosted audit, not the clean consumer environment, executed the
external repository. The consumer environment lacked Docker and the PDF extra;
that missing-capability path was checked only for conservative failure. No branch
merge, tag, registry publication, GitHub Release, PyPI publication, public
deployment, adoption, or production-readiness claim was made.

The remaining public CLI publication gate is an explicit reviewed release
decision. Hosted-service governance and deployment gates remain separate and
open.
