# P1B-DESIGN / ZERO-FIT — DESIGN_READY / NO FIT AUTHORIZED

**Acceptance protocol: `dual_tree_pre_and_post_publication_v1`.** Gate A: isolated pre-publication R3, full selection 437/437 passed, including all three unchanged historical synthetic rehearsals; skip/xfail/deselect 0. Gate B: published F, 434 of 437 passed, including the new post-publication isolation regression 3/3; the other 431 passed tests plus those three regressions comprise the 434, not 437 passes. The three historical parameters `test_p1a3_r3_full_authored_guard_collect_publish_reconstruct_rehearsal[1]`, `[2]`, and `[3]` are **EXPECTED_PRE_PUBLICATION_ASSERTION_ON_PUBLISHED_TREE**, because their unchanged last assertion requires the now-published genuine MD to be absent. They are not skipped, xfailed, deselected or counted as passed. The new regression verifies that both genuine files remain byte-identical and that the synthetic output remains isolated. Historical tests and P1A3 evidence were not modified. See `p1b-structured-set-design.json` for the machine-readable protocol and results.

**Design only. No fit, inference, FULL5, VAL or held is authorized.** One hypothesis: independent candidate BCE plus probability-NMS/postprocessing and per-fold thresholds/gates need not optimize the *ordered list* under contractual greedy matching and corpus-micro SpanF1; clean gating alone cannot address positive-answer errors. One proposed intervention: **greedy-order-aware listwise structured head and deterministic ordered-set decoder**. The control remains the unchanged W7/W8 frozen scorer and its own saved policy on the same outer folds. No causal claim is established.

## 1. Authenticated facts and evaluator

Source F `bbf084c323af0e5dbfc00e743b84e25b6fcd1b1e`; P1A3 run 49601847023 attempt 1. JSON SHA256 `974e43fe8063fd9640b9de11ea042d05a83aef9656c3c3bc81f982dc1ea5b5ea`, MD SHA256 `9e897a6576e915741f307755a455d8599c8b802eefe5d024213d42b97428add1`. Assertions in the synthetic test read only that committed public JSON. W8 TP/FP/FN by fold: 10/21/25, 12/12/39, 12/19/29, 14/14/34, 20/20/18; total 68/86/145, F1 0.37057220708446864 and token FPR 0.32083333333333336. Clean FP 60, positive-answer FP 26. Pair existence TP/FP/FN/TN=94/60/101/296; positive 195, clean 356. **Correction:** 195+356=551; this is the measured C population. Gold spans=213, not 190; W8 output histogram has only 0/1 spans.

Contract `spanver/evaluate.py`: inclusive Unicode character offsets, IoU = max(0,min(end)-max(start)+1)/(max(end)-min(start)+1), threshold >=0.5. Process predictions in emitted order; for each, match the unused eligible gold of highest IoU, lower original gold index on a tie. TP = matches; FP=number predicted−TP; FN=number gold−TP. Type does not affect TP. Pair existence is `bool(predicted)` versus `bool(gold)`. A token is covered if **either token endpoint** is inside an interval; token counts use the set union of covered tokens. Neither token FP nor TN equals span FP.

`v7_candidate_stacking.decode_policy` sorts probabilities descending with coordinate tie-break, filters min words, greedy NMS (`IoU > threshold`) and count cap. With an extended config, `postprocess_spans` applies postprocessing; its extended branch sorts `(start,end)` before snapping/merging. Legacy no-merge branch may preserve order. `v7_selection_repair.decode` optionally gates to empty, otherwise calls this native decoder. Chosen spans, their final list order, and evaluator results are three distinct objects. An unordered-set/Hungarian objective is **not** the contract: a synthetic case in tests has greedy TP 1 in one order and 2 in the reversed order. Maximum matching appears only as conceptual negative contrast, not as an evaluator or target.

## 2. Explicit postprocess P and scope of intervention

Freeze the candidate universe, 16 input feature values, original inclusive geometry and upstream scorer. The structured arm has **one** pre-registered native postprocess config `CONFIGS[4]`: max 3 spans, NMS IoU 0.1, min 1 token, no snap, no merge. This is an existing native config, not an additional decoder search. Prefix scores are strictly decreasing by generation step; equal choices use coordinate `(start,end)` ascending. Thus `P(prefix)` is the native probability-ordered NMS list. Snap and merge are identity for this particular config. For correctness, tests separately exercise the existing extended postprocessor's sort/merge and native minimum length; those alternative configs are not experimental choices.

Important difference: W8's frozen control uses `CONFIGS[0]` (same geometry/NMS/minimum but **max 1**). Replacing that count cap by 3 for the new structured arm is an explicit part of the *single* intervention, not byte-equivalent control and not a claim that W8 already emits multiple spans. P is fixed before any outer C; no gold at inference. If the actual upstream source does not supply the needed frozen candidates/features with verifiable exclusion, future fit is blocked, not silently replaced.

Bounded active set is the first **8 unique coordinates** by the frozen base score, ties by coordinates. No padding candidates, no candidate generator modifications. `K_cap=3`; at cap inference STOP is deterministic. These are fixed runtime safeguards, not selected on VAL or outer C. Duplicate coordinates collapse before selection. The cap and shortlist can drop a true span; report this as a stage limitation, not universe absence.

## 3. Training-only greedy oracle and one primary objective

For pair x, candidates `c_i`, gold `g_j`, training-only admissibility `A_ij=1[IoU(c_i,g_j)>=.5]`; A is not a license to award multiple TP. Let `P` above transform a candidate prefix and `G(P(prefix), gold)=(TP,FP,FN)` be the exact ordered greedy evaluator. Fix baseline corpus pseudo-counts `B=(1,0,1)` and `u(prefix)=micro(B+G(...))`. Begin with empty prefix. At each step consider each remaining candidate; append the one giving maximal **strictly positive** `u` increment, tie by coordinate, and recompute P and greedy G. Stop on no strict improvement, `K_cap`, exhausted candidates, or after M additions. Clean `M=0` has target `[STOP]`; no eligible candidate yields `[STOP]`. This is a deterministic local training target `Y*`, **not** a global maximum and not a new contractual matching rule. Gold and oracle targets are A-only inside the permitted training partition.

The head outputs one finite real candidate logit `z_i` and one STOP logit `z_stop` from frozen input features, once per pair. Scores remain fixed across steps; the PL denominator changes with the remaining set. For remaining set R, `p_t(j)=exp(z_j)/[exp(z_stop)+sum_{i in R} exp(z_i)]`, likewise STOP. Teacher-forced probability `Pθ(Y*,STOP)=prod_t p_t(y_t) * p_{K+1}(STOP)`; STOP is explicit even for a target at cap. Clean loss includes `−log p_1(STOP)`. Scores are **not** assumed calibrated across folds.

The one primary batch objective is

`L = (1/B) sum_x [−log Pθ(Y*_x,STOP|x)] + [1 − 2 sum_x Eθ TP_x / (2 sum_x Eθ TP_x + sum_x Eθ FP_x + sum_x Eθ FN_x + 1e−8)]`.

The expectations enumerate the bounded listwise PL distribution, with forced deterministic STOP at inference cap, apply P to every list, then calculate exact *contractual greedy* counts against A-only gold. This is a differentiable **ratio-of-expected-counts surrogate**, not exact expected F1 and not a guarantee of improved held F1. Enumerating up to `sum_{k=0}^3 8Pk=401` outcomes/pair is a training cost, not inference against gold. Equal coefficient 1 for the corpus term is fixed before C. An all-clean batch has zero numerator; its listwise STOP term still penalizes emission. Wrong emission against an unmatched gold creates both FP and FN; its F1 cost relative to abstention depends on the corpus denominator, not a universal per-pair constant. Listwise labels alone are not a proof of calibration or of population-level Bayes consistency. `N=0` gives STOP probability 1; duplicate intervals collapse; `M>1` admits multiple targets when P retains them. Tiny finite-difference tests use invented inputs only.

## 4. Inference ordered decision

Given shortlisted candidate logits and STOP, define independent **decision proxies** `q_i=sigmoid(z_i−z_stop)`. They are not asserted to be calibrated posterior TP. Let `p0=softmax(z,STOP)[STOP]`. For the output `S=P(prefix)`, let `C(t)` be candidates in S whose inclusive interval covers either endpoint of token t. Define

`Eproxy_tFP(S)=sum_{t:C(t) nonempty} product_{i in C(t)} (1−q_i)`;
`U(S)=log(p0)+sum_{i in S}[q_i−lambda(1−q_i)]−0.01 Eproxy_tFP(S)`.

This independence approximation is only an expected-token-FP **proxy**, not a guarantee of actual token FPR or a surrogate for its contractual denominator. `score(empty)=log(p0)`. At each step, rank remaining candidates by logit descending and coordinate tie-break; STOP wins a logit tie. Tentatively append the best candidate, rerun P, and accept only if U strictly increases by >1e−12; otherwise STOP. Repeat up to 3; return P's ordered list exactly. Actual <=.40 is tested on excluded C with contractual token counts, not inferred from q. Synthetic controlled logits demonstrate that an order can yield two greedy TPs where its reverse yields one; this decoder is **not** guaranteed to know the better order without gold.

Fixed FP-cost grid `(0, .25, .5, 1)` is global per fitted policy; 0.01 token proxy coefficient fixed. Within each outer training partition, use inner held-C counts from provenance-verified excluded models to select one grid point by the original selector, then lock it for that outer C; aggregate **counts**, never scores across folds. No independently tuned outer-C threshold, no VAL fallback. If required inner exclusions/source hashes are not provable, no fit/evaluation. Selector among policies with actual tokenFPR <=.40 remains `(SpanF1, FPR<=.38, −FPR, candidate_threshold is None, −grid_index)`. Every new policy truly has no candidate probability threshold, so component four is `True` for all and cannot secretly break ties. The cost is a separate versioned field, not a fake threshold. `.35/.38` budgets are sensitivity only, no failure fallback.

## 5. Numerical headroom, not a held forecast

For `G=213`, `FN=213−TP`, F1>=.50 iff `3TP>=FP+213`:

| fixed FP | minimum TP | resulting FN |
|---:|---:|---:|
|86|100|113|
|60|91|122|
|40|85|128|
|26|80|133|

At FP=26, TP=80: 160/319 > .50. Removing only 60 clean FP while preserving all other counts gives 136/307=0.44299674267100975. Increasing TP by 12–32 under these FP examples must also satisfy **actual** tokenFPR <=.40. 101 positive pairs emitted nothing, but seven counts do not identify universe/ordering/merge/STOP loss stages or the number of all missed spans attributable to them.

A: 551 unique pairs, 10,085 candidates, 213 gold; 201 individual exact anchors, nine further individually representable, three absent. `402/414=0.97101449` and `420/423=0.99290780` are conditional marginal arithmetic bounds with zero FP, **not** simultaneous contractual ceilings. Simultaneous greedy/P ceiling is `null`: no authorized ordered A-only simulation of joint geometry. Saved design anchor reuse was zero, not a universal injectivity theorem. W7/W8 parity holds in all five folds; fold 4 disabled gate `None` wins because five survived the earlier tie components and grid index 0 wins last. Same-index ranker−frozen F1 at frozen policy: +.01135, −.14338, −.06545, −.12017, −.16907; not evidence for another unconstrained ranker.

## 6. Future fit pre-registration — NOT authorization

Only one structured arm and W7/W8 frozen control; same five outer folds and their **existing** split hashes, verified against saved source bindings, not guessed here. Frozen upstream encoder, lexical, IDF, features and candidate geometry. Seed 20261203; float64 CPU, Adam learning rate .001, 20 epochs, batch size 16, L2 0.001, no early stopping, no favorable retry. Listwise NLL and micro term coefficients 1; oracle pseudo-count `(1,0,1)`; epsilon `1e−8`; fixed grid and P above. Permitted execution requires a separate GO with resource/provenance validation. Outer C has no gradient update; its counts are evaluation only after inner selection. Never call fitted-A scores OOF. A head-OOF may be claimed only when all upstream base/lexical/IDF/meta fits exclude that head partition; otherwise absent with `head_fitted_on_all_A_no_nested_head_oof_saved`. VAL150/held/T remain closed.

GO for a **proposal** to evaluate later, not permission to run it: all five valid receipts; pooled outer-C structured micro-F1 > frozen control and > W8 0.37057220708446864, and >.40 with actual tokenFPR <=.40; paired fold summaries against both controls; gain must include TP increase or reduction of positive-answer FN/FP, not only clean abstention. Publish W8 clean-only counterfactual, multi-span emission/recovery and order collision rate. If F1<=.40, FPR>.40, missing receipt or clean-only improvement: **NO VAL / NO FULL5**, bounded negative result and STOP. Never hide fold regressions or rerun favorably.

## 7. Separate physical members and ownership

Private artifact arrays may contain row-specific data only within their own split. Each writer receives a typed split-scoped handle and rejects foreign-split IDs before writing; root manifest owns hashes only. `R`=rows, `C`=flattened candidates, `K=3`, `D=16`, `G`=gold, `L`=grid length 4, offsets length R+1. All NPZ arrays use numeric little-endian dtypes, finite float64 unless integer/bool specified, no pickle/object arrays. All row IDs are opaque fixed 32-byte hashes and appear only in that split's private row-order member, never public; validate membership against a separately pinned split manifest, not an ID prefix.

| owner/member | Exact private keys and shapes |
|---|---|
| A writer `A-only/A-row-order.json` | schema enum; split=`A`; row_hashes `[R]` hex64; no C/T IDs |
| A writer `A-greedy-oracle-targets.npz` | `row_offsets:int64[R+1]`, `candidate_indices:int32[R,K]` with −1 padding, `target_lengths:uint8[R]`, `stop_mask:bool[R,K+1]` |
| A writer `A-listwise-scores.npz` | `row_offsets:int64[R+1]`, `logits:float64[C]`, `stop_logits:float64[R,K+1]` |
| A writer `A-stage-aggregates.json` | exact scalar nonnegative integers `rows,gold,representable,oracle_TP,oracle_FP,oracle_FN`, schema enum |
| A writer `A-fit-receipt.json` | schema, split=`A`, fold:uint8, seed:uint32, epochs:uint16, optimizer enum, code_sha256, split_sha256, head_oof enum absent/genuine, reason enum |
| A writer `A-head-oof-scores.npz` | **absent unless verified nested**; then `row_offsets:int64[R+1]`, `logits:float64[C]`, `exclusion_digest:uint8[R,32]` |
| C writer `C-only/C-row-order.json` | schema, split=`C`, row_hashes `[R]` hex64; no A/T IDs |
| C writer `C-listwise-scores.npz` | `row_offsets:int64[R+1]`, `logits:float64[C]`, `stop_logits:float64[R,K+1]` |
| C writer `C-ordered-decoder-trace.npz` | `row_offsets:int64[R+1]`, `selected:int32[R,K]` (−1 pad), `length:uint8[R]`, `stop_step:uint8[R]`, `postprocess_mask:bool[R,K]`, `order_changed:bool[R]` |
| C writer `C-seven-counts-and-stage-totals.npz` | `seven:int64[L,7]`; `stage:int64[L,8]` in fixed stage order below; totals only |
| C writer `C-policy.json` | schema, split=`C`, grid_index 0..3, fp_cost enum, `candidate_threshold:null`, `selector` five scalars, inner_source_sha256 hex64 |
| C writer `C-fold-receipt.json` | schema, split=`C`, fold:uint8, split_sha256, code_sha256, source_binding_sha256, selected_cost enum, `outer_gradient_updates=0` |
| future T writer `T-only/T-row-order.json`, `T-listwise-scores.npz`, `T-stage-totals.npz`, `T-receipt.json` | independent T IDs; respectively same split-specific row-order keys, C-score shapes with split T, `seven:int64[1,7]`/`stage:int64[1,8]`, and T receipt keys; no C fields |
| run-root writer `bindings.json` | schema; member table of `{split enum, name enum, bytes:uint64, sha256:hex64}`; no row IDs |
| run-root writer `split-and-code-pins.json` | schema; `fold_split_sha256[5]`, `base_commit`, `code_sha256`, `candidate_sha256`; hashes only |
| run-root writer `safety-receipt.json` | schema; fits, optimizer updates, inference and split access counters; closed explicit enums and counts |

C `stage` columns: universe absent; greedy oracle collision; target not in head top-list; early STOP; extra after optimal STOP; P changed TP/FP/FN; order changed greedy TP/FP/FN; clean emission. These are separate bounded event counters and may overlap; no fabricated exclusive first-loss partition. Counterfactual stage definitions must compare explicitly enumerated bounded prefixes/order with the same gold and P, and publish denominators. If such comparison is ambiguous or unmeasured, publish null with fixed reason. None is inferable from current seven counts.

Run-root binds exact byte SHA256 of every physical member; no common `C-T-*`, mixed gold or shared row-order. Aggregate-only exporter owns a **new** closed schema `p1b-structured-set-aggregate-v1`, raw JSON <=98,304 bytes, gzip mtime=0 no filename, SHA256 of raw/gzip/base64, <=132,000 base64 chars split into 1–3 <=48,000-char Checks parts with deterministic indexes and bounded receipt. No row IDs, strings from corpus, candidate coordinates, scores or per-row vectors may enter public JSON. The reference includes a minimal closed-schema validation demonstration; actual future writer must implement the full versioned member schemas above before any run. Canary tests reject T→C, C→A and corpus strings/IDs/vectors in the demonstration.

## 8. Complexity and safety

One batched head pass over N candidates; deterministic shortlist sorting `O(N log N)`, at most 3 autoregressive decisions over <=8 active candidates, P comparisons `O(K_cap²)` plus token-coverage proxy `O(K_cap*T)`; no gold or N×M matrix at inference. With a cached shortlist, no beam search; beam=1 is the only fixed deterministic simplification. Training-only enumeration worst case 401 lists per pair plus greedy checks, memory O(401·K) when streamed. Actual wall time and calibration reliability are **not measured**.

For 1k/50k/2M tokens, token coverage storage is O(T) (approximately 1 KB/50 KB/2 MB at one byte per token, excluding features/model/runtime), or bounded chunks with identical token-union accounting; candidates and model features add O(ND), hardware/batching unspecified. No measured latency estimate can be inferred from operation counts. Historical warm 1k **0.05129 s exceeds 0.03 s**; targets 50k <=1 s and 2M <=60 s remain unverified. If projected cost exceeds any target, the only allowed simplification is the already-fixed beam=1/8-candidate shortlist; if still too slow, STOP rather than modify hypothesis or retune on VAL.

Residual nulls: genuine head OOF, C candidate scores/ranks/margins, full per-gold stage losses and span transitions, type breakdown, calibration shift, simultaneous greedy/decoder ceiling, actual latency. No null is replaced with fitted-A or count proxies. **Design-only. Fit / FULL5 / VAL / held not authorized. Full STOP.**
