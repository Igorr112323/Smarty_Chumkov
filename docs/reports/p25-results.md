# P25 policy-only fallback: adaptive TRAIN FULL5

[Preregistration](p25-fallback-prereg.md) commit `5174e9e`, [C selection](p25-c-selection.json) commit `23345aa`, selected before target dispatch; [target aggregate](p25-full5.json), [journal](p25-access-journal.json). Two policy vectors fixed per fold, frozen outputs retained unless empty; only original GBM+small decoder threshold changed. C grid 0 to 1 by .05; off = no fallback. No fit or feature stacking. P24-C gate remains failed and is not reinterpreted.

CI C `50129067370` job `154571161447`; target `50129653542` job `154573238803`; both individual jobs success. Overall workflows include unrelated failures. Canary passed; all C choices bound before T; frozen and GBM member SHA / dropped T counts in journal. Target = adaptive TRAIN, not blind. VAL and held not opened.

## Own-C sweep

Below pooled F1/FPR applies the same displayed threshold to all C folds; this table is descriptive, not the selected fold-dependent policy or a new pooled selection. Full 22×5 fold matrices in C JSON.

| Threshold | Span TP/FP/FN | Token FPR | Span F1 |
|---|---|---:|---:|
| off | 68/93/145 | 0.332068 | 0.363636 |
| 0.00 | 131/420/82 | 0.841443 | 0.342932 |
| 0.05 | 125/353/88 | 0.785342 | 0.361795 |
| 0.10 | 119/299/94 | 0.719196 | 0.377179 |
| 0.15 | 113/267/100 | 0.671577 | 0.381113 |
| 0.20 | 107/232/106 | 0.627827 | 0.387681 |
| 0.25 | 104/211/109 | 0.602158 | 0.393939 |
| 0.30 | 96/184/117 | 0.550074 | 0.389452 |
| 0.35 | 92/168/121 | 0.519940 | 0.389006 |
| 0.40 | 90/153/123 | 0.482068 | 0.394737 |
| 0.45 | 86/140/127 | 0.460491 | 0.391800 |
| 0.50 | 80/128/133 | 0.428125 | 0.380048 |
| 0.55 | 77/118/136 | 0.392783 | 0.377451 |
| 0.60 | 73/113/140 | 0.381920 | 0.365915 |
| 0.65 | 73/107/140 | 0.366071 | 0.371501 |
| 0.70 | 72/103/141 | 0.356250 | 0.371134 |
| 0.75 | 71/99/142 | 0.343527 | 0.370757 |
| 0.80 | 69/95/144 | 0.337500 | 0.366048 |
| 0.85 | 68/94/145 | 0.334226 | 0.362667 |
| 0.90 | 68/93/145 | 0.332068 | 0.363636 |
| 0.95 | 68/93/145 | 0.332068 | 0.363636 |
| 1.00 | 68/93/145 | 0.332068 | 0.363636 |

Selected independently on own-C, not on pooled table:

| Fold | Best threshold | Best span / F1 / FPR | Conservative threshold | Conservative span / F1 / FPR |
|---|---|---|---|---|
| 0 | off | 10/22/25 / 0.298507 / 0.397422 | off | 10/22/25 / 0.298507 / 0.397422 |
| 1 | 0.55 | 16/21/35 / 0.363636 / 0.391598 | 0.75 | 14/15/37 / 0.350000 / 0.276819 |
| 2 | off | 12/22/29 / 0.320000 / 0.368098 | off | 12/22/29 / 0.320000 / 0.368098 |
| 3 | 0.55 | 18/27/30 / 0.387097 / 0.346435 | 0.65 | 16/22/32 / 0.372093 / 0.305759 |
| 4 | off | 20/20/18 / 0.512821 / 0.362416 | off | 20/20/18 / 0.512821 / 0.362416 |

| C pooled chosen family | Span TP/FP/FN | Token TP/FP/FN/TN | F1 | FPR |
|---|---|---|---:|---:|
| best | 76/112/137 | 4567/5030/2829/8410 | 0.379052 | 0.374256 |
| conservative | 72/101/141 | 4357/4635/3039/8805 | 0.373057 | 0.344866 |
| off | 68/93/145 | 4067/4463/3329/8977 | 0.363636 | 0.332068 |

## Target FULL5 raw counts

Span TP/FP/FN (TN N/A); token and answer TP/FP/FN/TN. 551 pairs, 213 gold spans.

| Fold | Arm | Span | Token | Answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | best | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 0 | conservative | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513514 | 0.306356 |
| 1 | best | 7/30/28 | 451/1268/376/1525 | 14/23/18/55 | 0.194444 | 0.453992 |
| 1 | conservative | 6/20/29 | 434/783/393/2010 | 12/14/20/64 | 0.196721 | 0.280344 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172414 | 0.270319 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183 | 0.431794 |
| 2 | best | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 2 | conservative | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636 | 0.344336 |
| 3 | best | 17/33/24 | 837/1214/432/2046 | 23/27/12/48 | 0.373626 | 0.372393 |
| 3 | conservative | 16/30/25 | 747/1054/522/2206 | 21/25/14/50 | 0.367816 | 0.323313 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000 | 0.274847 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610 | 0.250000 |
| 4 | best | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| 4 | conservative | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111 | 0.192413 |
| pooled | best | 77/125/136 | 4700/5042/2696/8398 | 106/96/89/260 | 0.371084 | 0.375149 |
| pooled | conservative | 75/112/138 | 4593/4397/2803/9043 | 102/85/93/271 | 0.375000 | 0.327158 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369231 | 0.313318 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492 | 0.307738 |

## Verdict and VAL preparation

Conservative wins the specified numeric criterion **.375000 @ .327158**, with +3 span TP and +7 span FP compared with frozen. Best is **.371084 @ .375149** and does not pass. Paired point ΔF1/ΔFPR for conservative: **+.005769/+ .013839** vs frozen; **+.008508/+.019420** vs GBM+small. Best Δ vs frozen **+.001854/+.061830**, vs GBM+small **+.004592/+.067411**. These are not confidence intervals; the study and selection are adaptive, and two registered vectors were evaluated.

The [research configuration](p25-conservative-config.json) pins the historical five-fold thresholds and decoder members; it is not an independently deployable VAL profile. This request simultaneously grants conditional VAL sanction and explicitly prohibits VAL, so VAL remained closed under the restrictive reading. Before a VAL experiment one must resolve that contradiction and specify how the fold-dependent policies map to one frozen VAL profile; no T-based re-selection or model refit is authorized by this result. Held remains closed.
