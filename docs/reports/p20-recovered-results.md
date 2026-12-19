# P20 recovered FULL5 (adaptive, nonblind)

Original 49953024762; 39 original shards + fold 3 shard 7 repeated in recovery 50023166657. All C policies selected before T. Recovery aggregation succeeded; CI publication as check failed, artifact persisted by 50028888791. Original failed shard cause unknown, log EOF; no tuning. Raw individual data never published. Counts below: span TP/FP/FN, token and answer TP/FP/FN/TN.

| fold | arm | span | token | answer | F1 | FPR |
|---|---|---|---|---|---:|---:|
| 0 | GBM-plus-small-fusion-FULL5 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513514 | 0.306356 |
| 0 | P20 | 2/48/36 | 67/278/1313/2255 | 10/36/26/39 | 0.045455 | 0.109751 |
| 0 | frozen-TV0-e6 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432 | 0.384919 |
| 1 | GBM-plus-small-fusion-FULL5 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183 | 0.431794 |
| 1 | P20 | 4/35/31 | 37/207/790/2586 | 5/29/27/49 | 0.108108 | 0.074114 |
| 1 | frozen-TV0-e6 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172414 | 0.270319 |
| 2 | GBM-plus-small-fusion-FULL5 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636 | 0.344336 |
| 2 | P20 | 0/0/51 | 0/0/1941/2666 | 0/0/47/63 | 0.000000 | 0.000000 |
| 2 | frozen-TV0-e6 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357143 | 0.329332 |
| 3 | GBM-plus-small-fusion-FULL5 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610 | 0.250000 |
| 3 | P20 | 0/37/41 | 26/222/1243/3038 | 7/29/28/46 | 0.000000 | 0.068098 |
| 3 | frozen-TV0-e6 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000 | 0.274847 |
| 4 | GBM-plus-small-fusion-FULL5 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111 | 0.192413 |
| 4 | P20 | 2/39/46 | 61/188/1918/2000 | 10/25/35/40 | 0.044944 | 0.085923 |
| 4 | frozen-TV0-e6 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085 | 0.323126 |
| pooled | GBM-plus-small-fusion-FULL5 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492 | 0.307738 |
| pooled | P20 | 8/159/205 | 191/895/7205/12545 | 32/119/163/237 | 0.042105 | 0.066592 |
| pooled | frozen-TV0-e6 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369231 | 0.313318 |

Paired aggregate point differences (not confidence intervals): `{"GBM-plus-small-fusion-FULL5": {"span_f1_delta": -0.3243868834389639, "token_fpr_delta": -0.24114583333333334}, "frozen-TV0-e6": {"span_f1_delta": -0.3271255060728745, "token_fpr_delta": -0.2467261904761905}}`. Policies ['all', 'all', None, 'half', 'all']. Threshold >.372 not reached; no new VAL.
