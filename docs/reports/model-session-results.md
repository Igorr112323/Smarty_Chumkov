# PR50 — measured model, calibration and delivery results

This is a **development evidence report, not product acceptance**. All quality/size/timing figures below come from the linked CI reports; local unit tests are not acceptance. No held inference or selection. M19/#26 remains CLOSED for its approved structural scope.

## Evidence identities

- Clean independent head fits and exact per-type val controls: [47242973864](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47242973864), source `dd913bf52c3a4f11c44763b59a46d1abc86ffefe`.
- Shipped-head frozen val re-evaluation, feature meaning tests and offline extracted-ZIP model CLI: [47244307336](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47244307336), source `f96270b18598b5ce7d3792ab5fc20c661ae80b3d`, artifact `model-delivery`.
- Head: `6b5b532d66c6ae2b99b73a10df52c1dfe6487238de1bf160908745be503da4e5`, 441571 bytes. Encoder/tokenizer bundle: `0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0`.
- Python ZIP: 330621 bytes, SHA `0f09c2f9d66e7b9bc36e51d1288e9f8fac14bea556ea2b9837284e308120a0f8`; [package CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47244316500). Package bytes also checked in the delivery workflow.
- `data/model_head_evidence.json` records the original clean fit identity, matrix/cache SHA, parameters, exact independent repeat and all raw train/val matrices. This is not `data/runtime_provenance.json` or full-runtime acceptance.

## Runtime and feature repair (D4 #31 / M9 #16 / D5 #32 / M17 #24)

- Five channels for every answer encoder token, with original inclusive character offsets: document-attention share; normalized document-attention entropy; cosine to mean retrieved-document hidden vector; whole-word document overlap; lexical epistemic-cue membership.
- The last two are explicitly **lexical per-token channels**, not transformer uncertainty, number-missing, stem-support or hallucination probabilities. Four actual meaning tests passed in CI (including supported/missing numbers, subword locality, cue locality, attention distribution/cosine direction and full answer windows). Width-only tests do not establish M9.
- Frozen encoder context remains bounded: answer windows128 tokens, at most2 retrieved document chunks, up to256 document tokens/chunk. It is not full-document entailment. Head/tokenizer/feature schema and lexical/precision components are SHA-bound.
- Two independent CI processes fit fresh estimators from the verified approved-train feature matrix; exported weights match exactly. Feature reuse was restricted by registry, encoder, augmentation, source/AST and cache hashes; it was not reuse of a fitted historical head.
- Runtime is **90% lexical + 10% model**, with val-selected per-type thresholds, margin.01, risk-first NMS and max1. Lexical remains the stdlib default; model is explicit and never silently falls back.
- Extracted-ZIP CLI ran outside checkout with sockets denied: exit0 and exact span/ai_share equality with runtime. The CI artifact contains external `weights.zip`, head, provenance and SHA256SUMS. Those weights are not included in the small ZIP or Windows exe.
- Empty answers retain ai_share=0 even when the measured affine curve has a positive intercept; fit bytes are unchanged. This is an empty-denominator contract fix, not a new calibration fit.

```sh
python -m spanver verify --backend model --weights models/rubert-tiny2 --answer answer.txt --document doc.txt
```

## Frozen evaluator: raw counts

Protocol1.0.0, whitespace tokenizer, inclusive IoU≥.5, prediction-order greedy matching; span TN/FPR are null. Selection uses approved train/val only.

| Split | Level | TP | FP | FN | TN | F1 | FPR |
|---|---|---:|---:|---:|---:|---:|---:|
| train | span | 1710 | 294 | 230 | None | 0.8671399594320487 | None |
| train | token | 38380 | 6535 | 5489 | 63530 | 0.8645701928275364 | 0.09327053450367516 |
| train | pair | 1775 | 229 | 33 | 547 | 0.9312696747114375 | 0.29510309278350516 |
| train | fragment | 1702 | 290 | 2713 | 28772 | 0.5312938972998283 | 0.009978666299635263 |
| val | span | 25 | 46 | 24 | None | 0.4166666666666667 | None |
| val | token | 1015 | 967 | 504 | 2478 | 0.5798343330477007 | 0.2806966618287373 |
| val | pair | 38 | 33 | 8 | 71 | 0.6495726495726496 | 0.3173076923076923 |
| val | fragment | 25 | 45 | 60 | 1244 | 0.3225806451612903 | 0.03491078355314197 |

The independent shipped-runtime val matrices exactly match the selected CI fit. Semantic is **30/32**, clean8/8, errors22/24; development control28/28. Both remaining failures still have two gold spans but only one matched prediction. The required pre-runtime diagnosis was published in [#28](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7397327738); see [diagnosis](model-session-diagnosis-2026-12-03.md). No semantic fixture was used by training/selection.

The lexical control remains 24TP/46FP/25FN, SpanF1.40336134453781514; the ensemble is 25TP/46FP/24FN, SpanF1.4166666666666667. Baseline FN25 and ensemble FN24 are different measurements, not a corrected evaluator. Pair F1 is slightly worse, not an across-the-board win.

**Session goals not achieved:** SpanF1≥.45=false; tokenFPR≤.35=true; semantic32/32=false. The earlier gate SpanF1≥.40/FPR≤.40 does not replace the semantic32 requirement or broader M1–M7 targets.

## Model trajectory and encoder Plan B

The exact lexical alpha0 control is included for every fresh head; coarse multi-span coordinate search is explicitly not exhaustive. Val selected max1 for every tested cell. There is no evidence of a trajectory toward.50; increasing the frozen-head contribution mostly hurts:

| Fresh head | Model weight | Val TP/FP/FN | SpanF1 | TokenFPR | Max spans |
|---|---:|---|---:|---:|---:|
| classifier / 100 / leaves15 | 0.0 | 24/46/25 | 0.40336134453781514 | 0.2775036284470247 | 1 |
| classifier / 100 / leaves15 | 0.1 | 24/47/25 | 0.4 | 0.2806966618287373 | 1 |
| classifier / 100 / leaves15 | 0.25 | 15/17/34 | 0.37037037037037035 | 0.15007256894049348 | 1 |
| classifier / 100 / leaves15 | 0.5 | 23/58/26 | 0.35384615384615387 | 0.3416545718432511 | 1 |
| classifier / 100 / leaves15 | 0.75 | 16/29/33 | 0.3404255319148936 | 0.22612481857764877 | 1 |
| classifier / 140 / leaves31 | 0.0 | 24/46/25 | 0.40336134453781514 | 0.2775036284470247 | 1 |
| classifier / 140 / leaves31 | 0.1 | 24/47/25 | 0.4 | 0.2806966618287373 | 1 |
| classifier / 140 / leaves31 | 0.25 | 15/17/34 | 0.37037037037037035 | 0.15007256894049348 | 1 |
| classifier / 140 / leaves31 | 0.5 | 14/20/35 | 0.3373493975903614 | 0.18548621190130624 | 1 |
| classifier / 140 / leaves31 | 0.75 | 20/48/29 | 0.3418803418803419 | 0.34310595065312044 | 1 |
| quality_regression / 140 / leaves15 | 0.0 | 24/46/25 | 0.40336134453781514 | 0.2775036284470247 | 1 |
| quality_regression / 140 / leaves15 | 0.1 | 25/46/24 | 0.4166666666666667 | 0.2806966618287373 | 1 |
| quality_regression / 140 / leaves15 | 0.25 | 15/14/34 | 0.38461538461538464 | 0.12685050798258346 | 1 |
| quality_regression / 140 / leaves15 | 0.5 | 15/14/34 | 0.38461538461538464 | 0.12714078374455734 | 1 |
| quality_regression / 140 / leaves15 | 0.75 | 23/47/26 | 0.3865546218487395 | 0.31059506531204645 | 1 |

Decision: **do not add lexical exceptions or force max2 to pass two known fixtures**. Prefer a new, separately preregistered task-adapted encoder/adapter experiment over a wider threshold search on this tiny val.

Concrete Plan B (planned, NOT trained or delivered here):

1. Keep the current pinned encoder as a control; fit a task-specific adapter/last encoder block only on approved-train document/candidate support labels, without semantic fixtures, held, historical forests or caches. Use the unchanged candidate universe. Publish the exact training/sampling/context/optimizer specification before any fit.
2. Preserve the five channels' definitions and offsets; version any changed feature representation. Bind adapter/base encoder/tokenizer/source/schema and refit a fresh head in CI. Repeat adapter/head fitting independently with pinned CPU/BLAS/torch/sklearn and exact saved-state comparison.
3. Evaluate lexical + adapted-model score blends on val under the same frozen evaluator, exact max1 control and declared multi-span alternatives. No special sentence-only/compound reinterpretation. Compare all raw matrices; use SpanF1≥.45 and tokenFPR≤.35 as session gates, then semantic clean8/errors≥22 as post-selection regression checks (target32). Keep the existing shipped head unless a new candidate genuinely improves.
4. Assess semantic adequacy, not only architecture size or component reproducibility. The separate scratch char-encoder repeat is lineage evidence, not evidence that it is a Russian entailment replacement. A larger external encoder would require separately pinned source/tokenizer/license/provenance and a new reproducible CI experiment; no historical checkpoint is implicitly promoted.

## Recall analysis only — no candidate-generation changes

| Gold type | Matched | Score/gate/selection | Filtered | No candidate |
|---|---:|---:|---:|---:|
| number | 7 | 2 | 0 | 0 |
| entity | 3 | 2 | 0 | 0 |
| contradiction | 3 | 6 | 0 | 0 |
| unsupported_addition | 10 | 10 | 1 | 0 |
| scope | 0 | 1 | 0 | 0 |
| temporal | 1 | 2 | 0 | 0 |
| omission | 1 | 0 | 0 | 0 |
| **total49** | **25** | **23** | **1** | **0** |

Every individual gold span has a raw candidate with IoU≥.5; this is reachability, not a simultaneous one-to-one oracle score. Of24 remaining FN,23 survive candidate/filter stages but lose to scoring/gating/selection; one is filtered. This directs the next model/data experiment toward support/ranking/granularity and domain/label analysis, not candidate expansion. Frozen evaluator, fixtures and candidate generators were not edited.

## M8 #15 — measured separate source curves, acceptance FAILED

[CI47243184884](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47243184884), source `8c83e56841d894c7e8f9479d6e2fab82475c97d1`. Sixty train mixtures from12 source groups, thirty source-disjoint val mixtures from6 groups, all retained. Count-only adaptation uses up to40 available sentences rounded down to a multiple of4, recording actual counts and exact quarter-source labels. No prediction-error-based group removal.

| Backend | Slope | Intercept | Val max error | Mixture LOO | Source-group LOO | Accepted |
|---|---:|---:|---:|---:|---:|---|
| lexical | 1.5262258410150755 | 0.0038428900087232876 | 0.48009999999999997 | 0.08309999999999995 | 0.08120000000000005 | False |
| model | 1.8850962636286175 | -0.10569711058189424 | 0.48109999999999997 | 0.08440000000000003 | 0.0826 | False |

Five manually chosen points and mean head-risk proxy are removed. Exact CI-fitted config bytes are shipped as **experimental**, with config hash and failed validation in `data/share_calibration_evidence.json`; `ai_share_validation_accepted=false`. File availability / `ai_share_calibrated=true` is NOT acceptance. The verifier correctly rejects the source-disjoint max-error checks while confirming config identity; no fit bytes were edited to fix the empty-answer contract.

Both train LOO checks pass, but independent-source validation fails badly. Model cosine adds almost no generalization here. A document-overlap deficit is a support/novelty signal, not a source-identity or authorship label: response sentences can be supported or copied. Next calibration work must address that mismatch and source-length/domain shift, not simply interpolate more points or remove difficult val sources. The labels are synthetic document/response source fractions, **not reliable human/AI-origin truth**. M8 remains OPEN.

## Windows M18 #25 and release blocker

- Latest source-`f96270b` [Windows CI47244316522](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47244316522): 7275410 bytes, SHA `78f8b662b79b7d4b0740c96367f91ba0412e63ddd8d51e9f2e03fa58e79901bc`, two byte-identical builds, Windows10.0.26100/AMD64; standalone verify/version exit0 outside checkout.
- The actual prerelease attempt [47243055861](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47243055861), source `491eddc2e12bb776fd5bf77d43ff5920842a0531`, built a7227726-byte exe/passport but `gh release create` failed HTTP403, `Resource not accessible by integration`. No actual Release is verified; [blocker in#25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25#issuecomment-7397849406). GitHub connection/publication permissions need attention. No credentials were requested.
- This is a standalone **lexical** Windows preview, not a model-in-9MB claim. The existing all-M1–M20 same-SHA `release.yml` gate was not weakened; an explicitly scoped M18 prerelease is not full-product acceptance. #25 remains OPEN.

## Other measured limitations and repository state

- [Speed CI47244316662](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47244316662), source `f96270b`: lexical1k.03144410400000197s vs.025 target; model1k.26898732399999403s,50k2.1172807319999976s vs.8 target,2M answer and2M+2M scenarios time out. Successful offline delivery is not speed acceptance.
- Dashboard collection now retains separate same-SHA dispatcher component runs instead of discarding all but the last; model raw matrices/failed session targets are separate from lexical/held metrics. Width-only or partial/fallback/offline-unproven reports cannot close M9/M17; failed source validation cannot be hidden by an `all_pass` flag. README/STATUS were not hand-edited.
- PR50 remains draft, no main merge and no new issue closure. Approved structural M19/#26 closure is preserved. Product quality, failed calibration, Windows publication and full-runtime provenance remain explicitly separate open work.
