# P22 C-only full-document EN fit gate

[Preregistration](p22-gate-prereg.md) before this run. XLM-R-base full-parameter SGD on the same pinned 256 RAGTruth EN rows as P21, one epoch; 256/256 documents presented in full, 831 chunks, 992 supervised windows, 496 updates. Each 256-token document chunk and 512-token answer-window was trained as a separate example; inference max-pools answer-token probabilities over chunks. This matches full-document presentation, not a max-pooled training loss. Original RAGTruth licensing and source-rights caveats apply; no MT.

Own-C coverage: 551/551 documents, 1,414 chunks; no P22 T read. Exact rank AUC with midrank ties; answer target is any gold span and max pooled token score, token target is overlap of subword with gold span. Higher = unsupported. This is adaptive TRAIN, not a blind validation.

| C fold | pairs | token AUC | answer AUC |
|---|---:|---:|---:|
| 0 | 110 | 0.522810 | 0.563301 |
| 1 | 110 | 0.518303 | 0.660925 |
| 2 | 110 | 0.516396 | 0.634286 |
| 3 | 110 | 0.536048 | 0.717949 |
| 4 | 111 | 0.559878 | 0.658519 |
| pooled | 551 | 0.529564 | 0.650591 |

Pooled token positive/negative 13828/25295; answer positive/negative 195/356. Exact score histograms in [aggregate JSON](p22-gate.json). Predeclared gate required **both** pooled AUCs ≥.55: token gate does not pass, although answer-level AUC does. Therefore P22 is a scoped gate-negative and T is not accessed. Do not describe this as proof of no answer-level signal or all possible cross-lingual objectives.

CI run 50095230864, gate job 154452005022 success; Git aggregate persistence 50106086643. Overall workflow status may reflect unrelated jobs. No VAL/held.
