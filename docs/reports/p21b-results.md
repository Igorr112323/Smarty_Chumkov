# P21b full-document inference repair — adaptive FULL5

Prereq: [P21b prereg](p21b-prereg.md), commit `70e73e8` before T. Original P21 96-token inference document prefix is replaced with token-boundary chunks and tokenwise max pooling. 551/551 C and 551/551 T documents were presented completely as concatenated original-character chunks, each 100%, above 99%; C coverage was asserted before T. Each C and T pass comprised 1,414 document chunks and 299,624 original document tokens. This establishes presentation, not that the model learned to use the whole document. The model sees chunks separately; English training still used 96-token prefixes and 256 examples; long context training itself is not repaired.

CI 50055794768 job 154313583410 succeeded; overall workflow includes unrelated failed jobs. Aggregate persisted via 50063254974. All five own-C selections abstain. C diagnostic uses pair-wise max token risk, 10 bins: all 195 positive and 356 negative C pairs fall in [0,.1); all other bins 0. This coarse histogram does **not** establish that their distributions are identical inside that bin. The concrete selected policy is a negative result, not proof no cross-lingual signal exists. FULL5 and controls are adaptive TRAIN, not blind. Held/VAL not touched.

Span TP/FP/FN; token and answer TP/FP/FN/TN.

| fold | arm | span | token | answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513514 | 0.306356 |
| 0 | P21 | 0/0/38 | 0/0/1380/2533 | 0/0/36/75 | 0.000000 | 0.000000 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183 | 0.431794 |
| 1 | P21 | 0/0/35 | 0/0/827/2793 | 0/0/32/78 | 0.000000 | 0.000000 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172414 | 0.270319 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636 | 0.344336 |
| 2 | P21 | 0/0/51 | 0/0/1941/2666 | 0/0/47/63 | 0.000000 | 0.000000 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610 | 0.250000 |
| 3 | P21 | 0/0/41 | 0/0/1269/3260 | 0/0/35/75 | 0.000000 | 0.000000 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000 | 0.274847 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111 | 0.192413 |
| 4 | P21 | 0/0/48 | 0/0/1979/2188 | 0/0/45/65 | 0.000000 | 0.000000 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492 | 0.307738 |
| pooled | P21 | 0/0/213 | 0/0/7396/13440 | 0/0/195/356 | 0.000000 | 0.000000 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369231 | 0.313318 |

Paired aggregate point differences: `{"GBM-plus-small-fusion-FULL5": {"span_f1_delta": -0.36649214659685864, "token_fpr_delta": -0.30773809523809526}, "frozen-TV0-e6": {"span_f1_delta": -0.36923076923076925, "token_fpr_delta": -0.3133184523809524}}`. >.372@≤.40 gate did not trigger.
