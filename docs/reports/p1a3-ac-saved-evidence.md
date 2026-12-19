# P1A3S API-RETURN / ZERO-FIT — genuine saved A/C evidence

**COLLECTED / NO NEW FIT AUTHORIZED. Diagnostic only; no product/VAL/held PASS.**

## Source and isolation

Base `82c2cf73b55481208c7ce92297345ffe7b03215c`; executed SHA `5c8bc72719e653949db2fbc2d5c3b5a6277a0c27`; run **49601847023**, attempt 1; plan `0c1f8975ff1adb19b4bdf339fdca556d4821eb913441196a6c747bd3f8e91dbb`.
Six authenticated, unexpired bindings; outer size/SHA256 verified before directory/member IO. Only the unchanged 18/fold W7 and 25 W8 A/C allowlisted outer members were opened (115 total).
Private ZIPs were 0600 in 0700 temporary directories; cleanup finished before publication. Selected bytes lived only in private memory. T/mixed/gold/weights/VAL/held opens, fits, updates, scorer calls and reselection: **0**.
Checks REST API is the return channel: neutral diagnostic checks, no annotations, no storage/log download on the return path. Ordinary CI jobs are unchanged and do not execute for the sentinel.

| Source | Artifact | Verified ZIP SHA256 | Members |
|---|---:|---|---:|
|v7-wave7-selection-fold-0|16738244324|`cf7cd848d06299030e9647fbf140615ecacfe668e331b5710b24ebc0f6d85bc3`|18|
|v7-wave7-selection-fold-1|16738792885|`5eb5fefd0509ad501a89144bfffe611122f6b96517017460a137d9ceeeae5a66`|18|
|v7-wave7-selection-fold-2|16738826149|`e8b042c5217412a1e9e297e916ffad9e0e044c30674bea6e27bc0390551dc3cb`|18|
|v7-wave7-selection-fold-3|16739700438|`52835ed5715157ddbe9107d905501a99d4cfaa44cd4b20fedbfc847c8f20ac23`|18|
|v7-wave7-selection-fold-4|16738353893|`f2b2dd637f56789aa2360290c37ec0f3588e5e1c5fa1aa5c7ce2366704f73c80`|18|
|v7-wave8-fixed-policy-gate-FULL5|16739813923|`b8f07aeb50da23422f946f2a16bd4ba99ad0d69be7e1f3a20da4ee2625223145`|25|

## A: native universe and objective facts

| Fold | Pairs | Candidates | Gold | Representable | Exact | Absent | Reused-anchor pairs | BCE+ | BCE− | Localization BCE+ roles |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|0|330|6392|140|137|133|3|0|301|6091|158|
|1|331|6123|127|127|126|0|0|271|5852|142|
|2|331|5765|121|121|115|0|0|251|5514|126|
|3|331|5841|124|121|113|3|0|253|5588|126|
|4|330|6134|127|124|116|3|0|271|5863|141|

Private cross-fold closure: 551 distinct pairs, each in A exactly 3 times; 210/213 representable gold, 201 exact, 3 absent. C-only empty-count cardinalities are joined to A in memory, not inferred from anchor counts.
Individual representability is not simultaneous injective recovery. Anchor reuse and negative/localization-role counts are in JSON. No fitted-A scores or head-OOF quality were reconstructed.
All 16 excluded feature profiles are reported separately per fold: exact-anchor occurrences versus ALL nonmatching candidates on positive answers (not score-selected strongest negatives). Mean/std/median are rounded to six decimals. No cross-fold score calibration or nonlearnability is claimed.

## C: saved primary arms

| Fold | Arm | TP | FP | FN | SpanF1 | tokenFPR | Candidate threshold | Gate | Clean emitting pairs / FP spans |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|frozen|10|22|25|0.298507463|0.397422127|0.56|None|14 / 14|
|0|ranker|11|23|24|0.318840580|0.357679914|0.58|None|16 / 16|
|0|joint_gate|10|21|25|0.303030303|0.392051557|0.56|0.4|14 / 14|
|0|ranker_gate|11|23|24|0.318840580|0.357679914|0.58|None|16 / 16|
|0|W8|10|21|25|0.303030303|0.392051557|0.56|0.4|14 / 14|
|1|frozen|12|13|39|0.315789474|0.249062266|0.71|None|9 / 9|
|1|ranker|16|22|35|0.359550562|0.338709677|0.33|None|14 / 14|
|1|joint_gate|12|12|39|0.320000000|0.244561140|0.71|0.4|8 / 8|
|1|ranker_gate|16|21|35|0.363636364|0.331582896|0.33|0.4|14 / 14|
|1|W8|12|12|39|0.320000000|0.244561140|0.71|0.4|8 / 8|
|2|frozen|12|22|29|0.320000000|0.368098160|0.54|None|18 / 18|
|2|ranker|10|12|31|0.317460317|0.147546012|0.45|None|10 / 10|
|2|joint_gate|12|19|29|0.333333333|0.344785276|0.54|0.4|15 / 15|
|2|ranker_gate|14|24|27|0.354430380|0.385276074|0.17|0.6|17 / 18|
|2|W8|12|19|29|0.333333333|0.344785276|0.54|0.4|15 / 15|
|3|frozen|14|16|34|0.358974359|0.260968921|0.56|None|10 / 10|
|3|ranker|15|24|33|0.344827586|0.351462523|0.36|None|16 / 16|
|3|joint_gate|21|33|27|0.411764706|0.274223035|0.26|0.6|6 / 7|
|3|ranker_gate|18|26|30|0.391304348|0.378884826|0.24|0.5|15 / 15|
|3|W8|14|14|34|0.368421053|0.239031079|0.56|0.4|8 / 8|
|4|frozen|20|20|18|0.512820513|0.362416107|0.42|None|15 / 15|
|4|ranker|14|20|24|0.388888889|0.379786814|0.34|None|15 / 15|
|4|joint_gate|20|20|18|0.512820513|0.362416107|0.42|None|15 / 15|
|4|ranker_gate|14|19|24|0.394366197|0.376628504|0.34|0.4|14 / 14|
|4|W8|20|20|18|0.512820513|0.362416107|0.42|None|15 / 15|

These are own-C development counts, not T, held or unbiased policy-selection-corrected quality. Corpus SpanF1 is 2TP/(2TP+FP+FN), never a mean of pair F1. JSON retains all seven counts, pair existence and predicted/gold/clean-FP histograms.
All 12 saved W7 policies/fold are equality-audited under their ORIGINAL budgets (.35/.38 are historical sensitivity only). Five-fold threshold/decoder/gate stability and fixed-grid ±.01 threshold / all-12-decoder sensitivity summaries do not select or use replacement policies.
Same-policy-index ranker−frozen contrasts are separate from each-arm-own-policy contrasts. The latter mix score and C policy changes and are not causal scorer effects.

## C gate and policy-fixed effects

| Fold | Clean / positive | AUROC | AUPRC (tie-grouped AP) | W8 ΔTP | ΔFP | ΔFN | Clean / positive emitting abstentions |
|---:|---:|---:|---:|---:|---:|---:|---:|
|0|78 / 32|0.644230769|0.408244926|0|-1|0|0 / 1|
|1|63 / 47|0.726781493|0.613204745|0|-1|0|1 / 0|
|2|75 / 35|0.737904762|0.526785368|0|-3|0|3 / 0|
|3|65 / 45|0.783589744|0.756196699|0|-2|0|2 / 0|
|4|75 / 36|0.742592593|0.550120328|0|0|0|0 / 0|

JSON includes within-fold clean/positive quantiles {0,.05,.25,.5,.75,.95,1}, all ten fixed-threshold confusion/pass-rate tables, W7 policy-fixed frozen/ranker gate contrasts, W8 seven-count deltas, and rejected-answer versus changed-emitting-answer counts. Scores from different folds are never pooled.

## W7 ↔ W8 parity and original selector

All five genuine C orders, frozen base policy indices, all ten whole-answer masks and seven-count matrices agree exactly. Saved policy equality uses (SpanF1, FPR≤.38, −FPR, base candidate threshold is None, −index), restricted to FPR≤.40. Component four is constant for W8’s nonempty fixed base.

| Fold | Choice | Gate | TP | FP | FN | SpanF1 | tokenFPR | ≤.40 | ≤.38 | F1-tied eligible competitors |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|
|0|0|None|10|22|25|0.298507463|0.397422127|True|False|3|
|0|1|0.1|10|22|25|0.298507463|0.397422127|True|False|3|
|0|2|0.2|10|22|25|0.298507463|0.397422127|True|False|3|
|0|3|0.3|10|22|25|0.298507463|0.397422127|True|False|3|
|0|4|0.4|10|21|25|0.303030303|0.392051557|True|False|0|
|0|5|0.5|8|21|27|0.250000000|0.392051557|True|False|0|
|0|6|0.6|6|18|29|0.203389831|0.361618332|True|True|0|
|0|7|0.7|3|14|32|0.115384615|0.274615109|True|True|0|
|0|8|0.8|2|8|33|0.088888889|0.152882206|True|True|0|
|0|9|0.9|0|1|35|0.000000000|0.024346581|True|True|0|
|1|0|None|12|13|39|0.315789474|0.249062266|True|True|3|
|1|1|0.1|12|13|39|0.315789474|0.249062266|True|True|3|
|1|2|0.2|12|13|39|0.315789474|0.249062266|True|True|3|
|1|3|0.3|12|13|39|0.315789474|0.249062266|True|True|3|
|1|4|0.4|12|12|39|0.320000000|0.244561140|True|True|0|
|1|5|0.5|11|12|40|0.297297297|0.244561140|True|True|0|
|1|6|0.6|10|12|41|0.273972603|0.244561140|True|True|0|
|1|7|0.7|8|9|43|0.235294118|0.207051763|True|True|0|
|1|8|0.8|5|5|46|0.163934426|0.153413353|True|True|0|
|1|9|0.9|0|0|51|0.000000000|0.000000000|True|True|0|
|2|0|None|12|22|29|0.320000000|0.368098160|True|True|3|
|2|1|0.1|12|22|29|0.320000000|0.368098160|True|True|3|
|2|2|0.2|12|22|29|0.320000000|0.368098160|True|True|3|
|2|3|0.3|12|22|29|0.320000000|0.368098160|True|True|3|
|2|4|0.4|12|19|29|0.333333333|0.344785276|True|True|0|
|2|5|0.5|11|16|30|0.323529412|0.321165644|True|True|0|
|2|6|0.6|10|14|31|0.307692308|0.293558282|True|True|0|
|2|7|0.7|7|10|34|0.241379310|0.220552147|True|True|0|
|2|8|0.8|2|1|39|0.090909091|0.026380368|True|True|0|
|2|9|0.9|0|0|41|0.000000000|0.000000000|True|True|0|
|3|0|None|14|16|34|0.358974359|0.260968921|True|True|3|
|3|1|0.1|14|16|34|0.358974359|0.260968921|True|True|3|
|3|2|0.2|14|16|34|0.358974359|0.260968921|True|True|3|
|3|3|0.3|14|16|34|0.358974359|0.260968921|True|True|3|
|3|4|0.4|14|14|34|0.368421053|0.239031079|True|True|0|
|3|5|0.5|13|11|35|0.361111111|0.215722121|True|True|0|
|3|6|0.6|12|7|36|0.358208955|0.152193784|True|True|0|
|3|7|0.7|9|6|39|0.285714286|0.143967093|True|True|0|
|3|8|0.8|8|2|40|0.275862069|0.060786106|True|True|0|
|3|9|0.9|1|0|47|0.040816327|0.000000000|True|True|0|
|4|0|None|20|20|18|0.512820513|0.362416107|True|True|4|
|4|1|0.1|20|20|18|0.512820513|0.362416107|True|True|4|
|4|2|0.2|20|20|18|0.512820513|0.362416107|True|True|4|
|4|3|0.3|20|20|18|0.512820513|0.362416107|True|True|4|
|4|4|0.4|20|20|18|0.512820513|0.362416107|True|True|4|
|4|5|0.5|19|18|19|0.506666667|0.348993289|True|True|0|
|4|6|0.6|14|17|24|0.405797101|0.316620608|True|True|0|
|4|7|0.7|9|10|29|0.315789474|0.217133833|True|True|0|
|4|8|0.8|6|4|32|0.250000000|0.097118042|True|True|0|
|4|9|0.9|0|0|38|0.000000000|0.000000000|True|True|0|

**Fold 4:** gate disabled = True; saved winner index 0; decisive original selector component **earlier_grid_index**. Exact eligible/tie chain: `{"after_0_38":5,"after_FPR":5,"after_SpanF1":5,"after_candidate_empty":5,"after_index":1,"eligible":10}`.
`gate_threshold=null` means gate disabled / unchanged original baseline, NOT empty output. Exact selector tuples and all five decisive/tie chains are in JSON.

## Residual nulls and scientific limits

| Request | Status | Fixed reason |
|---|---|---|
|A_document_coverage_profiles|not_physically_opened|optional_A_records_not_allowlisted|
|A_genuine_head_OOF_scores_ranks_margins_stage|not_genuine_head_oof|head_fitted_on_all_A_no_nested_head_oof_saved|
|C_candidate_quantiles_AUROC_AUPRC_ranks_margins|not_physically_saved|candidate_scores_only_in_forbidden_mixed_member|
|C_all_candidates_high_or_low|not_physically_saved|zero_emission_does_not_imply_all_candidates_low|
|C_universe_absence_and_full_per_gold_first_loss|not_physically_saved|seven_counts_do_not_identify_candidate_or_gold_stages|
|C_paired_span_identity_transitions|not_physically_saved|seven_counts_do_not_identify_span_identity|
|A_C_four_gold_type_breakdowns|not_physically_opened|type_labels_only_mixed_gold|
|A_C_candidate_score_calibration_shift|not_genuine_head_oof|A_head_OOF_absent_and_C_scores_mixed|

Seven counts cannot identify candidate ranks/margins/probability quantiles, full per-gold first-loss stages or paired span-identity transitions. Zero emission does not mean all candidates score low. Base-inner-OOF features are not genuine head-OOF; proper nested OOF must exclude held head partitions from upstream fits as well.
No objective is declared causally responsible, no fitted-A quality is used as OOF, no automatic scientific successor is authorized. A future structured/set objective must explicitly align with corpus micro SpanF1, define score(∅) and clean loss; per-pair F1 is not equivalent.

## Reproducibility and STOP

Authored regression: 412/412 passed; groups `{"CI_evidence":25,"P1":14,"P1A":362,"W7":1,"W8":10}`; skips/xfails/deselection 0.
Two independent aggregate builds use identical verified selected bytes and are byte-identical. The recursive public schema permits only fixed keys/enums/hashes/scalars and bounded aggregate distributions. JSON ≤96 KiB; MD ≤300 lines. All old P1/P1A reports/exporter remain byte-identical.
**NO NEW FIT AUTHORIZED. No FULL5 execution, VAL/held, inference, reselection, rerun or successor. Full STOP.**
