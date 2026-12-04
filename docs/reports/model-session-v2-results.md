# PR50 continuation — CI receipts, 2026-12-04

Work remains on draft PR50 / `arena/a09b0669-smarty-chumkov`. No main merge, held reads, evaluator changes, historical forest promotion or #25 publication retry. `docs/model-session-v2.md` records experiments before their execution. Local unit tests are mechanical regressions, never product measurements.

## M8 / #15 — delivered restricted lexical contract, not authorship

The user explicitly accepted a lexical calibrated synthetic source-mixture estimator as the contractual M8 scope, with model-specific estimation experimental until separately validated. This is **not** a claim to infer human/AI authorship from arbitrary text.

- Original independent fit/validation CI: [47249260028](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249260028), source `d84899289b8d82132912bcc337e70c5bc71fc6a7`.
- Actual shipped runtime verification: [47251001661](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47251001661), source `c4ef7881a27bcda09519d87f0e32994c394797e0`.
- Exact config SHA-256: `865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9`.
- Original 12 train / 6 source-disjoint val groups, all 90 quarter mixtures retained (60 train / 30 val). No five manual curve points, dropped difficult source groups, val-label fitting or head-risk proxy.
- Signal: fraction of non-copied sentence units, normalized only for Unicode/case/whitespace. This has the same unit-count semantics as the declared synthetic source labels; support deficit / character weighting did not.
- Two independent fit processes matched exactly. The affine fit is slope1/intercept0 because train mixtures' raw unit-count signal matches their target; this is an observed CI fit, not hand-edited parameters.

| Contract/runtime | Source-disjoint val max absolute error | Mixture LOO | Source-group LOO |
|---|---:|---:|---:|
| Lexical estimator in lexical backend | 0.050000000000000044 | 0 | 0 |
| The SAME lexical estimator in model backend | 0.050000000000000044 | same lexical fit | same lexical fit |
| Model-specific estimator | **not accepted or shipped** | — | — |

The runtime verifier regenerated all30 val mixtures and compared their raw/predicted values to the original CI report. It checked config bytes/SHA, source provenance, unchanged signal/fit/predict AST, original independent-fit evidence, both actual backend fields, zero on empty input, and explicit experimental model-estimator status. All17 checks passed. The model/ensemble CLI also passed outside-checkout, network-denied extraction from the shipped package. Public JSON/error rows are available in CI Checks and artifacts. Historical ~.48 max-error curves are superseded, not relabeled as accepted.

Metadata identifies `ai_share_estimator=lexical`, `ai_share_signal_schema=sentence-copy-novelty-v1`, `ai_share_validation_accepted=true`, and `model_ai_share_status=experimental_not_shipped`; UI and scope explicitly say **NOT proof of AI authorship**. Calibration acceptance is scoped to these synthetic mixtures, not unconstrained real-world text or full product acceptance.

## Decoder-only first: negative unconstrained interval result

[47249259119](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249259119), source `d848992`, uses exact original candidates/features and unchanged frozen evaluator. Only approved val plus declared dev28 are inputs. The blind semantic suite is not read by selection.

| Backend/policy | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Dev |
|---|---|---:|---|---:|---:|
| Delivered lexical max1 control | 24/46/25/null | .40336134453781514 | 947/956/572/2489 | .2775036284470247 | prior28/28 |
| Lexical interval-evidence candidate | 18/33/31/null | .36 | 921/828/598/2617 | .24034833091436866 | 28/28 |
| Delivered90/10 ensemble max1 control | 25/46/24/null | .4166666666666667 | 1015/967/504/2478 | .2806966618287373 | prior28/28 |
| Ensemble interval-evidence candidate | 18/32/31/null | .36363636363636365 | 921/849/598/2596 | .24644412191582002 | 28/28 |

**Not promoted.** No cardinality cap is insufficient: joint excess-risk utility selects numeric atoms at the expense of useful localization. The next anchored-claim decoder is declared in the experiment specification and selected in CI on val/dev, not semantic32. Its result is pending at this report revision.

### Mandatory baseline ensemble FN by gold type

All49 val golds have raw candidates at IoU≥.5. Counts below come from the same CI decoder diagnostic; no candidate-generator expansion is justified by these val misses.

| Gold type | Matched | Score/gate/selection | Filtered | No raw candidate |
|---|---:|---:|---:|---:|
| number | 7 | 2 | 0 | 0 |
| entity | 3 | 2 | 0 | 0 |
| contradiction | 3 | 6 | 0 | 0 |
| unsupported_addition | 10 | 10 | 1 | 0 |
| scope | 0 | 1 | 0 | 0 |
| temporal | 1 | 2 | 0 | 0 |
| omission | 1 | 0 | 0 | 0 |
| **Total** | **25** | **23** | **1** | **0** |

### All46 baseline ensemble FP, by candidate type

| Predicted candidate type | Total | On clean pair | On error pair | No gold overlap | Localization overlap<.5 | Duplicate match |
|---|---:|---:|---:|---:|---:|---:|
| unsupported_addition | 34 | 22 | 12 | 26 | 8 | 0 |
| number | 11 | 10 | 1 | 10 | 1 | 0 |
| entity | 1 | 1 | 0 | 1 | 0 | 0 |
| **Total** | **46** | **33** | **13** | **37** | **9** | **0** |

The unconstrained interval policy lowered addition FP34→13 but raised number FP11→17 and lost7TP. Positive-margin per-type thresholds are selected on val and are not evaluator/type-match changes. Raw matrices, FN stage coordinates and baseline/post-selection per-type FP are public in `decoder-selection.json`.

## Plan B actually trained — initial negative result

[47249792458](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249792458), source `a2f462c`, trained a NEW pooled-hidden MLP adapter on the exact frozen base encoder. Base encoder tensors were **not** fine-tuned, and no historical adapter was renamed. Approved train only:8393 sampled candidates,3265 positive, positive rows replicated3×. Pinned NumPy1.26.4 / sklearn1.5.2 / SciPy1.14.1, Haswell OpenBLAS, one thread, seed0. Two independent fresh fits exported identical bytes; stdlib/sklearn maximum probability error4.551914400963142e-15.

| Adapter weight, same interval decoder selected on val/dev | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Dev |
|---|---|---:|---|---:|---:|
| 0 control | 18/32/31/null | .36363636363636365 | 921/849/598/2596 | .24644412191582002 | 28/28 |
| .1 | 18/35/31/null | .35294117647058826 | 943/991/576/2454 | .2876632801161103 | 28/28 |
| .25 | 18/37/31/null | .34615384615384615 | 952/1011/567/2434 | .2934687953555878 | 28/28 |
| .5 | 17/84/32/null | .22666666666666666 | 969/1166/550/2279 | .3384615384615385 | 28/28 |

Best adapter weight0, gain0, not promotable. Also below the actual delivered max1 ensemble .4166667 above; the additional loss is due to decoder, so this is not falsely presented as a pure adapter-only drop from .4167. A parallel fresh two-fit experiment with the anchored decoder uses the same train specification and untouched val/dev selection perimeter. No acceptance32 detail is being used to select either experiment.

## Proposed RAGTruth expansion: audited, NOT approved for this fit

Same decoder CI source audit: `ragtruth_ru.jsonl` has6000 pairs/7830 spans, `ragtruth_ru_negative.jsonl`1500 negative pairs. Invalid coordinates0, opaque protected/val document overlap0. It is machine-translated Russian with transferred original labels, not12k manually verified Russian spans. Sources are not in approved `data-v4.1.0`; no unregistered data was passed into the trainer or silently added to the frozen manifest. A separately approved versioned train-only extension is needed; this is a data permission/provenance blocker, not evidence of absent candidates in the current val.

## Remaining acceptance

- Anchored decoder val/dev and any promotion: pending.
- Full post-freeze semantic32: pending for the selected new decoder; no fixture-based iteration.
- SpanF1≥.45/tokenFPR≤.35: not yet established by the initial interval/adapter experiments.
- Actual shipped-head50k/2M speed rerun: pending. Preserve original .025/.8/45 gates and report the requested .03/1/60 limits separately.
- All regression tests, empty answer and offline package parity will be rerun on final selected runtime.
- #25 remains paused, #26 remains structurally closed, PR50 remains draft.
