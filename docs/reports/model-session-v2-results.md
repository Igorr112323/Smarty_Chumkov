# PR50 continuation — CI receipts, 2026-12-04

> **Historical v2/v3 snapshot.** For the later exact v4 freeze and renewed controls, use [model-session-v3-results.md](model-session-v3-results.md): semantic 32/32 in both backends, 654 CI regressions, actual larger-encoder negative, and still-failing val F1 / model 1k / cold50k. The older numbers below are retained as historical evidence, not current acceptance.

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

**Not promoted.** No cardinality cap is insufficient: joint excess-risk utility selects numeric atoms at the expense of useful localization. The next anchored-claim decoder is declared in the experiment specification and selected in CI on val/dev, not semantic32. Its CI result47250997299 is also negative: both backends23TP/54FP/26FN, SpanF1.36507936507936506, dev28/28; ensemble token1000/967/519/2478, FPR.2806966618287373. Neither candidate is promoted. Subsequent v2/v3 structured-evidence selections and the final frozen v3 runtime verification are recorded below; only the non-regressing v3 candidate is promoted.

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

Best adapter weight0, gain0, not promotable. Also below the actual delivered max1 ensemble .4166667 above; the additional loss is due to decoder, so this is not falsely presented as a pure adapter-only drop from .4167. The second fresh two-fit experiment [47251252079](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47251252079) at c4ef788 repeats the comparison with the anchored decoder. Independent weights match again, export probability error3.774758283725532e-15. Again best adapter weight0, gain0, not promotable. No acceptance32 detail is used to select either experiment.

| Adapter weight, same anchored decoder selected on val/dev | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Dev |
|---|---|---:|---|---:|---:|
| 0 control | 23/54/26/null | .36507936507936506 | 1000/967/519/2478 | .2806966618287373 | 28/28 |
| .1 | 20/50/29/null | .33613445378151263 | 865/968/654/2477 | .2809869375907112 | 28/28 |
| .25 | 18/37/31/null | .34615384615384615 | 808/676/711/2769 | .19622641509433963 | 28/28 |
| .5 | 17/72/32/null | .2463768115942029 | 815/1151/704/2294 | .33410740203193035 | 28/28 |

The actual Plan B request is fulfilled as a measured negative result, not as an unexecuted plan or a claim of base-encoder fine-tuning. It does not justify replacing the current90/10 ensemble.

## Proposed RAGTruth expansion: audited, NOT approved for this fit

Same decoder CI source audit: `ragtruth_ru.jsonl` has6000 pairs/7830 spans, `ragtruth_ru_negative.jsonl`1500 negative pairs. Invalid coordinates0, opaque protected/val document overlap0. It is machine-translated Russian with transferred original labels, not12k manually verified Russian spans. Sources are not in approved `data-v4.1.0`; no unregistered data was passed into the trainer or silently added to the frozen manifest. A separately approved versioned train-only extension is needed; this is a data permission/provenance blocker, not evidence of absent candidates in the current val.

## Current acceptance after the frozen v3 checks

- V3 is frozen/promoted at9033527 after val/dev-only CI selection; earlier negative decoders/adapters are not promoted.
- Full post-freeze semantic control: **30/32, clean8/8, errors22/24**, in BOTH backends. Regression floor holds, but the32/32 target **FAILS**. No case-level inspection or acceptance-driven retuning follows this control.
- Ensemble val **SpanF1.4369747899159664 <.45**; tokenFPR.2809869375907112≤.35. Lexical SpanF1.4406779661016949 also misses.45. Quality acceptance remains incomplete.
- Final actual-head50k/2M warmed scenarios pass BOTH gate sets; model1k.042210481s still fails BOTH. Model cold50k1.458654306s is separate and above1s. The prior slower CI samples remain recorded below, not replaced or hidden.
- Final delivery CI47255491709: **627 passed,0 failed/errors/skipped**, explicit empty-answer/intercept test passed; active lexical confidence, full feature equality, actual model predictions and network-denied outside-checkout CLI all verified.
- M8/#15 remains closed only for the proven lexical synthetic source-mixture estimator. Both actual Plan B experiments remain measured negatives, not an accepted adapter.
- #25 publication remains paused; #26 remains structurally closed; no held read, main merge or complete-product acceptance. PR50 remains draft.

## Exact speed acceleration — CI proof and actual shipped-head measurements

Runtime optimization at `5d6e3b6` retains the original source-bound full extractor for fit/cache provenance. [Actual delivery/equality CI47253046224](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47253046224) is **SUCCESS**: all150 approved val pairs plus4 synthetic empty/multi-window pairs (8900 token rows,3525 candidates) have byte-identical canonical token rows AND candidate vectors between the old full extractor and actual accelerated runtime. Both full-stream hashes are `eb242f7cb0033f57a0d6c5733458a1db4e4127773a7cce57f4d0d97a5ead4031`. Reference source/AST, feature meaning tests, entire unit regression step, current-val predictions and offline extracted CLI parity also passed. Contract M8 identity/withheld-mixture checks still pass unchanged.

This is not a missing-head/mocked benchmark or a global cache of user responses. The original delivered head SHA6b5b532d… and exact frozen encoder run normally. Artifact reuse persists only validated immutable model resources; token neural-input memoization and interval indexes are bounded and per-request. All answer tokens/windows and document retrieval are retained. Cold resource loading is reported separately, not hidden in a warmed figure.

[Speed CI47253051038](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47253051038), actual shipped runtime at5d6e3b6, **FAIL overall** because the1k gates do not all pass. Original frozen limits .025/.8/45 were NOT weakened; session limits .03/1/60 are additional columns. All below are direct CI measurements, seconds, not extrapolations.

| Backend / scenario | Cold | Worst warmed | Frozen gate | Session gate |
|---|---:|---:|---|---|
| lexical1k | .0737503300000526 | .0264465760000121 | **FAIL** >.025 | PASS≤.03 |
| lexical10k diagnostic | .1824895510000033 | .1679107090000116 | diagnostic | diagnostic |
| lexical50k | .08216026300010526 | .06241856900010134 | PASS≤.8 | PASS≤1 |
| lexical2M answer /5k document | 2.21219398300002 | 2.164998145000027 | PASS≤45 | PASS≤60 |
| lexical1k answer /2M document | 3.389891247000037 | 3.28214260499999 | PASS≤45 | PASS≤60 |
| lexical2M answer /2M document | 5.674413157000004 | 5.489595117000022 | PASS≤45 | PASS≤60 |
| model1k | 3.184344784000018 | .07351988499999607 | **FAIL** >.025 | **FAIL** >.03 |
| model10k diagnostic | 2.5517496499999197 | .38285483900006057 | diagnostic | diagnostic |
| model50k | 2.6101049180000473 | .4568320070000027 | PASS≤.8 | PASS≤1 |
| model2M answer /5k document | 15.031126253000025 | 12.433249580999927 | PASS≤45 | PASS≤60 |
| model1k answer /2M document | 7.3673862580000105 | 5.116749714000093 | PASS≤45 | PASS≤60 |
| model2M answer /2M document | 19.740566019000084 | 17.134521215000063 | PASS≤45 | PASS≤60 |

Original benchmark uses worst of5 warmed samples for<2M and1 warmed sample for2M, separate worker per scenario, with cold time also recorded. The1k failure remains visible; passing50k/2M does not close all speed metrics. These synthetic repeated-text protocol scenarios do not establish worst-case speed on arbitrary unique2M text.

## Third decoder-only result and final val-only refinement

[CI47253042251](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47253042251): v2 lexical24/45/25/null, SpanF1.4067796610169492, token947/924/572/2521 (FPR.26821480406386067); ensemble25/45/24/null, SpanF1.42016806722689076, token1015/935/504/2510 (FPR.2714078374455733), dev28/28. This is a real but small FP reduction; **.45 is not yet met**.

The now detailed ensemble FN breakdown is18 below per-type cut,5 eligible but suppressed in selection,1 precision-filtered,0 raw generation gaps. Most residual errors are ranking/localization, not a lack of candidate spans. The CI diagnostics show existing high-risk whole claims sometimes lose to slightly higher-risk tiny atoms. The last preregistered val/dev refinement adds a length prior to PRIMARY priority (without changing reported risk) and a joint support/content/cut/gate grid to avoid coordinate-search coupling. No new semantic32 result is read or used before that candidate freezes. Both negative Plan B runs remain rejected, not called quality-target passes.

## Final frozen v3: actual CI delivery, not complete quality acceptance

[Val/dev-only selection CI47254229503](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47254229503) at da427e5 produced the exact candidate bytes frozen in9033527. The original learned model SHA `235c3730fd8814dc5cdc1f97a2068a16dc7a6b918d512c864260ef3aea00f62e` is unchanged; no head or encoder is refitted locally. Ensemble alpha remains.1, not a lexical substitution. Only policy, matching span-confidence calibration and selection provenance change.

| Backend / policy | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Dev |
|---|---|---:|---|---:|---:|
| lexical original max1 | 24/46/25/null | 0.40336134453781514 | 947/956/572/2489 | 0.2775036284470247 | 28/28 |
| lexical frozen v3 | 26/43/23/null | 0.4406779661016949 | 1085/924/434/2521 | 0.26821480406386067 | 28/28 |
| ensemble original max1 | 25/46/24/null | 0.4166666666666667 | 1015/967/504/2478 | 0.2806966618287373 | 28/28 |
| ensemble frozen v3 | 26/44/23/null | 0.4369747899159664 | 1085/968/434/2477 | 0.2809869375907112 | 28/28 |

Val still contains150 pairs/49 gold spans. The ensemble gains2.0308pp SpanF1 over its original max1 control, but **does NOT reach.45**. This small non-regressing improvement is not labeled session acceptance.

The selected v3 policy has `max_spans=0`, primary length power.025, split coverage.8, minimum local alignment.5, novelty2 words, split risk drop.15, addition support cutoff.9 and minimum content2. Extra-unit strength is1: removing the cardinality cap alone does NOT establish recall of every independent error. Existing independently scored unit candidates may replace a compound, but restrictive evidence/score rules can still suppress valid units. No gold-aware splitting or matcher changes are used. Exact per-type thresholds/gate and both full raw matrices are in `data/decoder_selection_evidence.json` / `spanver/{model_head,multispan_config}.json`.

### Final ensemble FN by gold type (all49 golds accounted for)

| Gold type | Matched | Below type cut | Pair gate | Eligible, joint-selection miss | Filtered | Absent raw candidate |
|---|---:|---:|---:|---:|---:|---:|
| number | 8 | 0 | 0 | 1 | 0 | 0 |
| entity | 3 | 2 | 0 | 0 | 0 | 0 |
| contradiction | 3 | 5 | 0 | 1 | 0 | 0 |
| unsupported_addition | 10 | 8 | 0 | 2 | 1 | 0 |
| scope | 0 | 1 | 0 | 0 | 0 | 0 |
| temporal | 1 | 2 | 0 | 0 | 0 | 0 |
| omission | 1 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **26** | **18** | **0** | **4** | **1** | **0** |

No demonstrated raw generation gap: the remaining23 misses are18 below cut,4 joint selection and1 precision-filtered. This is a ranking/localization/evidence problem, not permission to add unregistered RAGTruth data.

| Final ensemble FP candidate type | Total (baseline) | On clean | On error pair | No gold overlap | Localization |
|---|---:|---:|---:|---:|---:|
| unsupported_addition | 32 (34) | 21 | 11 | 25 | 7 |
| entity | 1 (1) | 1 | 0 | 1 | 0 |
| number | 11 (11) | 10 | 1 | 10 | 1 |
| **Total** | **44 (46)** | **32** | **12** | **36** | **8** |

### Post-freeze blind control and actual delivered runtime

[Lexical semantic CI47255494747](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255494747) is **FAIL** at the full32 target:30/32, clean8/8, errors22/24; dev28/28. [Actual ensemble delivery CI47255491709](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255491709) independently reports the SAME counters on the frozen head. Ensemble semantic raw span TP/FP/FN/TN24/0/2/null, token118/0/4/67, pair-existence24/0/0/8. Detecting some error in every error-containing answer is NOT the same as correctly localizing every required error. Two strict cases still fail. No failed-case details were read to select another policy.

The delivery job is green because its explicit regression floor is clean8/errors≥22 plus val/runtime equality; its `session_targets` correctly retain `span_f1_ge_045=false` and `semantic32=false`. Green mechanical delivery is not green quality acceptance.

- Non-semantic unit suite: **627 passed,0 failed,0 errors,0 skipped**. The explicit empty-answer/positive-intercept check and all4 per-token meaning checks pass; these are separate receipt fields, not an inference from vector width.
- Active default lexical joint-confidence calibration is reproduced exactly, and actual runtime coordinates/risks match the frozen val report. Monotone/nonzero checks pass. Val in-sample Brier.2171707513 and conditional LOO.2355314643 are development calibration evidence, NOT an independent acceptance set or ai_share calibration.
- Exact fast/reference equality: 150val+4synthetic, 8900token rows/3525candidates; both canonical hashes in THIS run `ab06fb4c15244acb38ac89490fbc1830078cad5d228d01485292ea7813face45`. Reference source/AST checks remain pinned to c4ef788. No approximated feature or dropped window is substituted.
- Offline CLI: extracted outside checkout, network denied, actual ensemble output equals runtime. Source ZIP340981 bytes, SHA `d896ff4569d654e77f778b69a318b67295b3d19f728cf4a3cb8829671ce694f0`; head SHA `a3d67752906efac00914c67ea4e6ac4882aea5970f46e26dacd39370ddce76fe`; encoder SHA `0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0`.
- M8 is reconfirmed unchanged in both backends: all17 config/source/AST/independent-mixture/empty checks pass; maximum source-disjoint synthetic error.050000000000000044. Model-specific share remains experimental, not shipped as the contract estimator.

### Final actual frozen-head speed (same protocol, no cherry-picked retry)

[CI47255498718](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255498718) at9033527 is **FAIL overall**: the model1k gate remains red. Below are cold and worst warmed seconds from its actual runtime, not fitted/extrapolated timings. Frozen.025/.8/45 and session.03/1/60 limits are unchanged. This is a separate post-freeze run; earlier failures above remain valid observations.

| Backend / scenario | Cold seconds | Worst warmed seconds | Frozen gate | Session gate |
|---|---:|---:|---|---|
| lexical 1k | 0.153927102000 | 0.024467138000 | PASS | PASS |
| lexical 10k diagnostic | 0.168221605000 | 0.152676937000 | diagnostic | diagnostic |
| lexical 50k | 0.077102859000 | 0.059254084000 | PASS | PASS |
| lexical 2M answer /5k document | 2.124979246000 | 2.066981814000 | PASS | PASS |
| lexical 1k answer /2M document | 3.194085492000 | 3.149727716000 | PASS | PASS |
| lexical 2M answer /2M document | 5.280092064000 | 5.210835796000 | PASS | PASS |
| model 1k | 1.882788490000 | 0.042210481000 | **FAIL** | **FAIL** |
| model 10k diagnostic | 1.441509678000 | 0.207422439000 | diagnostic | diagnostic |
| model 50k | 1.458654306000 | 0.310860399000 | PASS | PASS |
| model 2M answer /5k document | 9.060787835000 | 7.607315300000 | PASS | PASS |
| model 1k answer /2M document | 3.921875025000 | 2.723915922000 | PASS | PASS |
| model 2M answer /2M document | 11.714903369000 | 10.348948063000 | PASS | PASS |

Final lexical gates pass in this run, though the earlier1k.02645s miss shows the frozen.025 boundary is tight. Model50k/2M warmed scenarios pass both sets, but model1k.042210481s exceeds BOTH.025/.03. Cold model50k1.458654306s exceeds1s: do not claim universal cold≤1s. The protocol uses5 warmed samples below2M,1 at2M, separate worker per scenario. These repeated-text synthetic cases do not establish a worst-case bound on arbitrary unique2M input.

### Packaging-only follow-up, no statistical selection

[Automatic Windows CI47255497617](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255497617) built identical7,288,236-byte EXEs but its standalone runtime **FAILED**: Windows `autocrlf` changed the raw `ranker_weights.json` bytes, correctly rejected by the new decoder binding. A local Git Windows-style checkout reproduced different component hashes (not a model fit/performance measurement). `.gitattributes` now pins packaged Python/JSON to LF; a regression exercises real `git -c core.autocrlf=true checkout-index` and asserts original bytes plus both decoder component hashes. SHA validation is NOT relaxed. This follow-up does not change the frozen head/config or source ZIP hash. Follow-up [Windows CI47257192865](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257192865) at455450b is **SUCCESS**: two identical7,287,138-byte EXEs, SHA `3ea96b9ab024e573994b58c593c6f9b6943f979face52cb33730521b8032e44f`, version/standalone Windows10+ smoke passed outside checkout. The former failed EXE is NOT presented as ready. [Package CI47257192921](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257192921) and [unit CI47257192861](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257192861) also pass; the source ZIP hash stays exactly the frozen d896ff45…. Current [Windows+passport CI47257819992](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257819992) at5ca9bb9 is also **SUCCESS**, with the SAME EXE SHA/size. It actually verified and retained the full `windows-passport.json`, notes, `SHA256SUMS`, `exe.json` and EXE together in artifact `windows-exe` ID15804522103 for90days. The standalone smoke passed; `publish-windows-preview` was **SKIPPED**. A prepared passport tag is not an already published Git tag/Release. [Package CI47257819901](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257819901) reconfirms the frozen ZIP/pin/CRC/size; [unit CI47257820024](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47257820024) passes as well. No release-upload retry is made; #25 remains paused.

### Ordinary metrics recheck and published receipts

[Metrics CI47255497758](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255497758) at the frozen9033527 runtime completed **FAIL** on the unchanged lexical development M1≥.55 target (actual.4406779661); its M2–M6 lexical checks pass. Independent lexical fit/reproduction, original precision/type configurations and **active joint-decoder confidence** all reproduce. Structural QC passes; the held-acceptance job is **SKIPPED**. This is not an all-green metrics run, a new promoted statistical selection or held quality acceptance.

Substantive public issue receipts, not only compressed machine annotations:
- [#28 final decoder/quality/delivery result](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7399938510).
- [#14 semantic30/32 remains red](https://github.com/Igorr112323/Smarty_Chumkov/issues/14#issuecomment-7399938864).
- [#17 model1k remains red](https://github.com/Igorr112323/Smarty_Chumkov/issues/17#issuecomment-7399790939), [#18 measured50k/cold distinction](https://github.com/Igorr112323/Smarty_Chumkov/issues/18#issuecomment-7399791300), [#19 all measured2M scenarios](https://github.com/Igorr112323/Smarty_Chumkov/issues/19#issuecomment-7399791672).
- [#25 current verified EXE/SHA/passport retained, publication paused](https://github.com/Igorr112323/Smarty_Chumkov/issues/25#issuecomment-7399939196).
- [#24 actual independent adapter fits, both negative](https://github.com/Igorr112323/Smarty_Chumkov/issues/24#issuecomment-7399198222), [#15 scoped lexical M8 closure](https://github.com/Igorr112323/Smarty_Chumkov/issues/15#issuecomment-7398969051).

After9033527, only checkout attributes, packaging/passport workflow/tests and these receipt documents change. `git diff 9033527 -- spanver` remains empty; frozen policy/head/config and source package bytes are unchanged. PR50 stays draft; no main merge or retry of the paused Release operation.
