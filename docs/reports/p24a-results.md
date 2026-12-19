# P24-A boundary snap — authorized FULL5

User authorized the previously registered T experiment; five own-C policies precommitted as `identity / shrink / identity / identity / identity`, no new variants or threshold selections on T. Preregistration [P24-A](p24-boundary-prereg.md), [authorization and frozen bindings](p24a-t-authorization.md); C run 50125032405. C selected policy changed one span and reduced token FP by one without changing span F1: small and adaptive, not blind evidence.

[CI 50127498305](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50127498305), job `154565627221` succeeded. The overall workflow failed on unrelated jobs, not this job. Mechanical protected non-selected row/emission canary passed; all five C selections fixed before any T outcome, authenticated member SHA / C and dropped-T counts in [access journal](p24a-access-journal.json). Mixed data was deserialized in CI and ID-filtered before reading selected gold/score fields. No VAL/held. The target result is adaptive TRAIN FULL5, not independent blind confirmation.

Span TP/FP/FN (TN not meaningful), token and answer TP/FP/FN/TN.

| Fold | Arm | Span | Token | Answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | P24-A | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513513514 | 0.306356099 |
| 1 | P24-A | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183099 | 0.431793770 |
| 2 | P24-A | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636364 | 0.344336084 |
| 3 | P24-A | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610390 | 0.250000000 |
| 4 | P24-A | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111111 | 0.192413163 |
| pooled | P24-A | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492147 | 0.307738095 |

P24-A changed **0 T spans** across 551 pairs, and is exactly identical to frozen on this T. Paired pooled point ΔF1/ΔFPR: frozen **0/0**, GBM+small **+0.002738623/+0.005580357**. These are not confidence intervals. Pooled F1 .369230769 is not >.372 at FPR .313318452: registered policy is a completed negative; no VAL or held was opened. P24 B and P3 fallback availability remain as described in the C report, not magically resolved by this result.
