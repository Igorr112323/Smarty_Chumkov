# P19b C diagnostics and dense grid FULL5

C-only nonblind repeat 50029121258: 551 judge requests, no zero-candidate pairs, 15 invalid/fallback, parser success 536/551 = 97.28%, 166 truncated documents. Histograms count **candidates**, not pairs; positive means answer has ≥1 gold span.

| C class (pair count) | risk .1 | risk .5 | risk .9 |
|---|---:|---:|---:|
| positive (195) | 453 | 24 | 466 |
| negative (356) | 672 | 40 | 914 |

The distributions differ, but direction is not useful evidence of quality and candidate counts are clustered within pairs; no inferential test is claimed. The output is not constant and parser failure alone does not establish a defect. Dense threshold grid repeat prereg `p19b-grid-prereg.md`: 50038413165; artifact persisted by 50055659233. All five C thresholds abstain. Scored outputs are discrete, so the finer grid adds no new distinct decision set to original grid for identical scores. Repeat is adaptive/nonblind, not independent.

Span TP/FP/FN; token and answer TP/FP/FN/TN.

| Fold | Arm | Span | Token | Answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513514 | 0.306356 |
| 0 | P19b | 0/0/38 | 0/0/1380/2533 | 0/0/36/75 | 0.000000 | 0.000000 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183 | 0.431794 |
| 1 | P19b | 0/0/35 | 0/0/827/2793 | 0/0/32/78 | 0.000000 | 0.000000 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172414 | 0.270319 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636 | 0.344336 |
| 2 | P19b | 0/0/51 | 0/0/1941/2666 | 0/0/47/63 | 0.000000 | 0.000000 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610 | 0.250000 |
| 3 | P19b | 0/0/41 | 0/0/1269/3260 | 0/0/35/75 | 0.000000 | 0.000000 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000 | 0.274847 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111 | 0.192413 |
| 4 | P19b | 0/0/48 | 0/0/1979/2188 | 0/0/45/65 | 0.000000 | 0.000000 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492 | 0.307738 |
| pooled | P19b | 0/0/213 | 0/0/7396/13440 | 0/0/195/356 | 0.000000 | 0.000000 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369231 | 0.313318 |

Paired aggregate differences: `{"GBM-plus-small-fusion-FULL5": {"span_f1_delta": -0.36649214659685864, "token_fpr_delta": -0.30773809523809526}, "frozen-TV0-e6": {"span_f1_delta": -0.36923076923076925, "token_fpr_delta": -0.3133184523809524}}`. The >.372 gate did not trigger; no VAL/held accessed.
