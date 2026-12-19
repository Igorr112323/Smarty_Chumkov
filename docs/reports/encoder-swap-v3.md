# PR50: actual replacement-encoder study (v3)

**Measured negative; no encoder promotion.** This is a frozen pretrained-encoder + freshly fitted task-head feature-layer study, not task fine-tuning of the base tensors. No held data was read. All quality/performance values below are from the same [CI47352197219](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47352197219), source `be374e46bff6b0a30e4ebeb4e743fda66db8901d`. Local tests are not acceptance.

## Identical-val / post-freeze-semantic / actual-speed comparison

Warm times are seconds, max of5 below2M /1 at2M in separate scenario workers. Cold uses the existing timer, not full process wall time; see [methodology](../protocol.md#9-методика-времени-обработки-cold-и-warm-публикация-существующей-методики). These older-source timing values must not be mixed with later runtime-optimization runs.

| Backend | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | New dev | Semantic clean + complete errors | Warm1k /50k /2M answer | Cold50k |
|---|---|---:|---|---:|---:|---|---|---:|
| Delivered tiny2 + v3 | 26/44/23/null | 0.436974790 | 1085/968/434/2477 | 0.280986938 | 0/20 | 8/8 + 22/24 = 30/32 | 0.069859205 / 0.414774563 / 10.169075758 | 2.337268508 |
| ruBERT-base int8 + matched v4 | 26/45/23/null | 0.433333333 | 1085/968/434/2477 | 0.280986938 | 10/20 | 8/8 + 24/24 = 32/32 | 0.228178495 / 1.031826726 / 10.773756067 | 6.370030662 |

**Decoder attribution control:** old tiny2 with the SAME v4 structure/val-priority cut+extra-strength search has SpanF1 0.433333333, raw 26/45/23/null, tokenFPR 0.280986938; new dev10/20, old dev28/28, post-freeze semantic32/32. Therefore the semantic gain is already present with the old encoder/changed decoder, not evidence of a larger-encoder gain. That coarse matched-control search fell below the delivered val floor, and is NOT a production non-regression pass. The replacement improves F1 by **0.000000000** versus this matched control and **−0.003641457** versus delivered (required ≥+0.020000000). All old/new head cells and this limitation are retained, not an exhaustive architecture-search claim.

## Source, exact weight budget, five features and independent fits

- Upstream `DeepPavlov/rubert-base-cased`, immutable revision `4036cab694767a299f2b9e6492909664d9414229`; provisioning [47350527378](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47350527378).
- Architecture: 177,853,440 parameters,768hidden/12layers/12heads,119547vocab. Dynamic qint8 Linear/fbgemm; float embeddings. Weights **454,977,407 bytes**, complete bundle **460,203,349 bytes** ≤530,000,000.
- Bundle identity `fce3c49ff48fdd238cb4d84133240961fefd0f97cb6acb79803d93e2a9bad25d`; quantized weight file SHA `80de37936cec8637e567421aa7b8f55aaf6f7cf312261408f4e3ed39433b18ce`; source tensors SHA `e5691c9cb13c98d396ae2e584f4d01a098fc9416a882425ece4359b807730890`.
- Safe offline reload uses primitive-int8 tensors + exact affine metadata under `weights_only=True`, never an unsafe pickle fallback. The first provisioning failure was fixed, not counted as a quality negative.
- Upstream model-card license metadata is **null/unresolved**. This is an experimental CI artifact, not a licensed/accepted public weight delivery. Nothing is added to Git or substituted into the product.
- Identical approved registry data-v4.1.0:2584train +400 existing train-derived microclaim units,150val. No new source, dev fit, acceptance fit or held access. Five per-token channels remain doc attention share, document-attention entropy, cosine proximity, document word overlap and token-local uncertainty. Last4 available attention layers; same retrieval and ALL answer windows.
- Fresh task-head matrix: 79,989 candidates, 8,819 positive. Three predeclared HGB grids ×alpha.1/.25/.5. Selected140-tree quality regressor/15leaves,alpha.1. Selected estimator is refit from scratch in a SECOND independent Python process: exported weights **byte-exact match**. All val exported/sklearn risks agree to1e-10.
- Original/reference and fast features match on ALL150val, 6,885 token rows/2,467 candidate vectors; stream SHA `a0222a1cae423af20c48a7e879ad8bf17bd89d2b41bd9d0d1d422a845beeb482`.
- Frozen candidate head SHA `05230d0351db522c6142a12e8982519dba2120d9721a08970e93ae848e7794fa` written BEFORE post-selection semantic imports/reads. Actual candidate runtime val equals selected cached features. No post-control refit. Only aggregate semantic counts are public in the experiment.
- Pins: NumPy1.26.4/SciPy1.14.1/sklearn1.5.2/Torch2.2.2CPU/Transformers4.44.2/HFhub0.24.7/tokenizers0.19.1/safetensors0.4.5; fixed hashseed0, Haswell/single-thread BLAS. CI full nonsemantic regressions: **638 passed,0skipped/failed**, including all4 meaning tests and empty-answer interception.

## All nine predeclared head/blend cells

Feasible is relative to the same-decoder control and its val floor, NOT the session0.47 target or product acceptance.

| Head | Trees/leaves | Alpha | Span TP/FP/FN | SpanF1 | TokenFPR | Old/new dev | Feasible |
|---|---|---:|---|---:|---:|---|---|
| classifier | 100/15 | 0.1 | 25/52/24 | 0.396825397 | 0.308853411 | 28/28 + 10/20 | False |
| classifier | 100/15 | 0.25 | 24/53/25 | 0.380952381 | 0.310595065 | 28/28 + 11/20 | False |
| classifier | 100/15 | 0.5 | 19/37/30 | 0.361904762 | 0.265892598 | 28/28 + 9/20 | False |
| classifier | 140/31 | 0.1 | 24/48/25 | 0.396694215 | 0.271407837 | 28/28 + 10/20 | False |
| classifier | 140/31 | 0.25 | 24/48/25 | 0.396694215 | 0.294629898 | 28/28 + 12/20 | False |
| classifier | 140/31 | 0.5 | 26/61/23 | 0.382352941 | 0.408708273 | 28/28 + 11/20 | False |
| quality_regression | 140/15 | 0.1 | 26/45/23 | 0.433333333 | 0.280986938 | 28/28 + 10/20 | True |
| quality_regression | 140/15 | 0.25 | 24/48/25 | 0.396694215 | 0.304208999 | 28/28 + 11/20 | False |
| quality_regression | 140/15 | 0.5 | 22/47/27 | 0.372881356 | 0.342235123 | 28/28 + 9/20 | False |

## All unchanged speed scenarios, cold / worst-warm seconds

| Scenario | Delivered tiny2 | Replacement base int8 | Frozen warm gate | Session warm gate |
|---|---|---|---:|---:|
| answer-1000 | 1.959110271 / 0.069859205 | 5.626399348 / 0.228178495 | 0.025 | 0.03 |
| answer-10000 | 2.145696733 / 0.300496818 | 6.207101094 / 0.886756026 | None | None |
| answer-50000 | 2.337268508 / 0.414774563 | 6.370030662 / 1.031826726 | 0.8 | 1.0 |
| answer-2000000 | 12.404726520 / 10.169075758 | 16.718360785 / 10.773756067 | 45.0 | 60.0 |
| document-2000000-short-answer | 6.025146728 / 4.063649663 | 10.086784528 / 4.427318022 | 45.0 | 60.0 |
| document-2000000-answer-2000000 | 16.406898557 / 14.175190218 | 21.673252589 / 16.003269298 | 45.0 | 60.0 |

50k replacement1.031826726s fails BOTH original≤.8s and additional≤1s warm gates; all2M scenarios pass, but are slower than old.1k and cold50k also fail. Repeated-text benchmark is not a bound for arbitrary unique text. No prediction cache, truncation/window dropping or lexical-only substitution was used.

## Decision and raw semantic matrices

| Post-freeze control | Span TP/FP/FN/TN | Token TP/FP/FN/TN | Pair TP/FP/FN/TN | Complete semantic cases |
|---|---|---|---|---|
| delivered | 24/0/2/null | 118/0/4/67 | 24/0/0/8 | 30/32 |
| matched_v4 | 26/0/0/null | 122/0/0/67 | 24/0/0/8 | 32/32 |
| replacement | 26/0/0/null | 122/0/0/67 | 24/0/0/8 | 32/32 |

**Do not integrate**: no≥2pp gain,50k and1k regression, slower long scenarios, cold50k failure, unresolved license. `all_pass=true` in the report means the **mechanical experiment, independent repeat and runtime comparison executed**; `promotable=false` is the integration decision. Session SpanF1≥.47 remains unmet. Delivery retains tiny2. The post-freeze semantic32/32 of this experimental candidate is not a reason to bypass val/speed gates or choose it on acceptance.

The bundle/head/passport and complete cell/benchmark evidence are retained in the linked CI artifacts; source/weight hashes above make the negative reproducible. No #25 publication/retry, held evaluation, matcher/denominator change, structural #26 reopening or merge is part of this study.
