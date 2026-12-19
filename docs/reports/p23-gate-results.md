# P23 own-C frozen-output complementarity gate

[Preregistration](p23-gate-prereg.md) before any P23 T. Source-bound original frozen policy reconstructed on each own-C; emitted spans labeled by original greedy IoU≥.5 matching. 551 C pairs, 161 emitted spans (68 TP, 93 FP); empty frozen outputs are excluded, so this gate does not directly test recovery on empties. Adaptive TRAIN, not blind. The four scores are tested in their registered direction (high = unsupported/frozen TP); no AUC direction flip or feature fusion.

| C fold | TP/FP | P19b | P20 | P11 teacher | P9 grounded |
|---|---:|---:|---:|---:|---:|
| 0 | 10/22 | 0.481818 | 0.500000 | 0.231818 | 0.450000 |
| 1 | 12/13 | 0.403846 | 0.500000 | 0.467949 | 0.634615 |
| 2 | 12/22 | 0.352273 | 0.500000 | 0.526515 | 0.598485 |
| 3 | 14/16 | 0.437500 | 0.500000 | 0.441964 | 0.718750 |
| 4 | 20/20 | 0.368750 | 0.500000 | 0.647500 | 0.485000 |
| pooled | 68/93 | 0.408523 | 0.500000 | 0.500316 | 0.557559 |

Each signal covered all 161 emitted spans; P19 invalid/fallback 2 emitted pairs, P20 retries 23 chunks and fallbacks 7; no P20 overlong answer. P20 vote fraction 0.5 AUC is a chance-level rank result, not proof of a constant score. P11 is a binary not-entailment score, not an identified contradiction probability. Exact AUC has within-pair dependence; no confidence interval is claimed.

Pooled gate threshold .60 for any registered signal was not met: **complementarity gate failed**. No P23 policy fitting or P23 T read; no claims about all possible veto signals. Fold P9 AUCs vary; choosing fold/direction after observing C is not permitted. Source-bound raw outputs remain CI; [aggregate JSON](p23-gate.json). CI run 50106294451, aggregation job 154537702969 success; workflow overall has unrelated failures. No VAL/held.
