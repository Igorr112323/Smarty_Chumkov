# P27 seed bagging and regularized scorer: adaptive TRAIN FULL5

[Preregistration](p27-variance-prereg.md), commit `d33a3ac`, before T. C-selected fitted heads/policies committed as `32d9c4c`, [selection](p27-c-selection.json), [portable heads](p27-heads-policies.json.gz); [access journal](p27-access-journal.json). CI C `50142737613` job `154619156016`, T `50143410344` job `154621519690`: both experiment jobs success; workflows also contain unrelated failures. Five C policies/heads fixed before any T; canary passed. No VAL/held in P27, no T tuning. TRAIN was previously reused, so this is adaptive development, not blind.

Seed-bag is three scorer heads on the same frozen A-inner-OOF matrix with seeds 20261203/20261217/20261229 and original stronger GBM parameters, same original upstream encoder/lexical and decoder; not three separately seeded encoders. The original-seed portable head reproduced saved frozen candidate probabilities exactly in all 5 C/T folds. Between seeds maximum score range was **0.0** in every C and T fold; this estimator was deterministic for these fits. The bag thus provides no effective model diversity on this data and has identical predictions/counts to frozen; it does not test seed-diverse end-to-end encoder training. Regularized candidate uses 120 vs 240 iterations, 7 vs 15 leaves, L2 4 vs .5, same features and upstream models; own-C selected thresholds `.60/.70/.50/.55/.60` with each frozen decoder.

## FULL5 raw counts

Span TP/FP/FN (TN N/A); token and answer TP/FP/FN/TN. 551 pairs, 213 gold spans.

| Fold | Arm | Span | Token | Answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | seed-bag | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | regularized | 16/21/22 | 903/1054/477/1479 | 20/17/16/58 | 0.426666667 | 0.416107383 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513513514 | 0.306356099 |
| 1 | seed-bag | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | regularized | 4/11/31 | 281/501/546/2292 | 7/8/25/70 | 0.160000000 | 0.179377014 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183099 | 0.431793770 |
| 2 | seed-bag | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | regularized | 12/18/39 | 909/806/1032/1860 | 17/13/30/50 | 0.296296296 | 0.302325581 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636364 | 0.344336084 |
| 3 | seed-bag | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | regularized | 13/21/28 | 624/939/645/2321 | 18/16/17/59 | 0.346666667 | 0.288036810 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610390 | 0.250000000 |
| 4 | seed-bag | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | regularized | 14/13/34 | 942/522/1037/1666 | 19/8/26/57 | 0.373333333 | 0.238574040 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111111 | 0.192413163 |
| pooled | seed-bag | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | regularized | 59/84/154 | 3659/3822/3737/9618 | 81/62/114/294 | 0.331460674 | 0.284375000 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492147 | 0.307738095 |

## Across-fold F1 variability

Population SD of five fold F1 values; descriptive only, folds are not independent repeats and SD is not a confidence interval or a causal variance estimate.

| Arm | Fold 0/1/2/3/4 | Mean | Population SD | Population variance |
|---|---|---:|---:|---:|
| seed-bag | 0.432432 / 0.172414 / 0.357143 / 0.350000 / 0.468085 | 0.356015 | 0.102124 | 0.010429 |
| regularized | 0.426667 / 0.160000 / 0.296296 / 0.346667 / 0.373333 | 0.320593 | 0.090657 | 0.008219 |
| frozen-TV0-e6 | 0.432432 / 0.172414 / 0.357143 / 0.350000 / 0.468085 | 0.356015 | 0.102124 | 0.010429 |
| GBM-plus-small-fusion-FULL5 | 0.513514 / 0.197183 / 0.363636 / 0.389610 / 0.361111 | 0.365011 | 0.100838 | 0.010168 |

The regularized SD .090657 is descriptively lower than frozen .102124 while pooled F1 is also lower; five folds do not prove a stable reduction under resampling.

## Paired pooled point deltas and verdict

| Candidate | vs | ΔSpanF1 | ΔtokenFPR |
|---|---|---:|---:|
| seed-bag | frozen-TV0-e6 | +0.000000000 | +0.000000000 |
| seed-bag | GBM-plus-small-fusion-FULL5 | +0.002738623 | +0.005580357 |
| regularized | frozen-TV0-e6 | -0.037770095 | -0.028943452 |
| regularized | GBM-plus-small-fusion-FULL5 | -0.035031472 | -0.023363095 |

Neither P27 candidate exceeds .372 at tokenFPR≤.40. This closes P27 and the authorized P2–P27 wave, not all possible methods. P25 conservative .375/.327158 remains adaptive TRAIN; P26 .306122/.353266 is its own common-.65 profile's authorized one-shot historically reused VAL, not P25 fold-vector validation or blind evidence. The earlier historical ≈.44 VAL is not this campaign's new result. Held remains closed and no new classes are authorized.
