# V6 QC — completed isolated OOF ablation

CI [47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113), source `e274889ddafd3473f985d3f7ce15f23828000a60`, attempt1: **SUCCESS**.
**18 fresh bundles +18 exact independent-process refits**, original retained models **0 refits**.
[Terminal receipt](../../../data/v6_qc_ablation_receipt.json); [unchanged full aggregate](ordinary-completed-selection.json).

## Fixed QC-reference points

| Arm | Span TP/FP/FN | Span F1 [component95% CI] | Token FPR [component95% CI] |
|---|---|---|---|
| Retained SELECT winner (0 refits) | 81/146/132 | 0.368182 [0.306604; 0.429908] | 0.397024 [0.335399; 0.457462] |
| Endpoint-QC | 75/133/138 | 0.356295 [0.294736; 0.417978] | 0.375893 [0.313875; 0.436379] |
| Matched6000 BEFORE (diagnostic) | 64/118/149 | 0.324051 [0.261728; 0.387097] | 0.367188 [0.304829; 0.427486] |
| Matched6000 AFTER | 64/118/149 | 0.324051 [0.261728; 0.387097] | 0.367188 [0.304829; 0.427486] |

Point-winner: **`retained_SELECT_winner`** under the unchanged registered QC selector, not a product promotion.
BEFORE is a faulty-label counterfactual, never an admission candidate. Every primary arm uses the same QC gold reference.

## Six registered TRAIN-effect contrasts

| Contrast | ΔSpan F1 [paired95% CI] | Holm6 p | ΔtokenFPR [paired95% CI] | Holm6 p |
|---|---|---:|---|---:|
| `synthetic6000_after_R4__vs__retained_SELECT_winner` | -0.044131 [-0.099555; 0.011150] | 0.721464 | -0.029836 [-0.091641; 0.030843] | 1.000000 |
| `synthetic6000_after_R4__vs__synthetic6000_before_R4` | 0.000000 [0.000000; 0.000000] | 1.000000 | 0.000000 [0.000000; 0.000000] | 1.000000 |
| `synthetic6000_after_R4__vs__winner_endpoint_QC` | -0.032244 [-0.080792; 0.015847] | 0.756762 | -0.008705 [-0.069510; 0.052279] | 1.000000 |
| `synthetic6000_before_R4__vs__retained_SELECT_winner` | -0.044131 [-0.099555; 0.011150] | 0.721464 | -0.029836 [-0.091641; 0.030843] | 1.000000 |
| `synthetic6000_before_R4__vs__winner_endpoint_QC` | -0.032244 [-0.080792; 0.015847] | 0.756762 | -0.008705 [-0.069510; 0.052279] | 1.000000 |
| `winner_endpoint_QC__vs__retained_SELECT_winner` | -0.011887 [-0.045983; 0.021401] | 0.973451 | -0.021131 [-0.064521; 0.020446] | 1.000000 |

**Principal synthetic-fix contrast:** `synthetic6000_after_R4__vs__synthetic6000_before_R4`.
Independent oracle: all6000 inputs /1300 proof-bound corrections; 221300 candidate rows; 0 binary-label changes; 15400 IoU-quality changes in 1300 pairs.
Frozen synthetic pretraining consumes vectors/binary labels/weights, **not IoU quality**; consumed interface is identical.
No labels, thresholds, weights, features, folds or learner were altered to manufacture a nonzero effect.

## Separate reference-only effects, not another training arm

These compare the **same frozen predictions** against old vs QC gold551 labels, affected by the nine endpoint fixes; they are **not** an evaluation on the1300 synthetic labels. All exact saved bootstrap draws are reused.
Family4 is reporting-only; it does not change the original six TRAIN contrasts, winner, fits or policies.

| Frozen predictions | ΔSpan F1 QC−old [paired95% CI] | Holm4 p | ΔtokenFPR QC−old [paired95% CI] | Holm4 p |
|---|---|---:|---|---:|
| Retained SELECT winner (0 refits) | -0.004545 [-0.014286; 0.000000] | 1.000000 | -0.001762 [-0.006213; 0.000980] | 0.764562 |
| Endpoint-QC | -0.004751 [-0.015000; 0.000000] | 1.000000 | -0.002050 [-0.006277; 0.000503] | 0.764562 |
| Matched6000 BEFORE (diagnostic) | -0.010127 [-0.025974; 0.000000] | 0.917554 | -0.002133 [-0.006242; 0.000318] | 0.764562 |
| Matched6000 AFTER | -0.010127 [-0.025974; 0.000000] | 0.917554 | -0.002133 [-0.006242; 0.000318] | 0.764562 |

## Provenance and limits

- Ordinary raw artifact **15984849400**, digest `sha256:048c8a79da4db3e782a7996d0f9fdc657675931335fdce87e5d2948c2aeef6bf`, expiry `2027-03-06T10:32:14Z`.
- 258 raw files / 261055800 bytes: matrices, row identities, refit proofs/models, policies, predictions, count matrices and saved draws. Large raw files remain in CI, not Git.
- Bootstrap:20000 draws, seed20261206, 533 document/source components; whole-pair sensitivity and simultaneous Bonferroni intervals are in the full report.
- CIs condition on fixed fits, labels and policies; they exclude annotation, selection and training uncertainty. A null paired contrast is not an independent population equivalence proof.
- Proof-boundary correctness is distinct from detector gain. The old800 subset contains only200 corrections; it was not substituted for all1300.
- Source proof/replay PASS does not certify unresolved natural labels:59 mismatch and32 overlap/type-conflict records remain unchanged; counts are not a label-noise estimate.
- This QC run performed no full-TRAIN final fit, VAL inference, held access, AI annotation, stacking or runtime promotion. The previously disclosed legacy PR TRAIN/VAL exposure is not erased.
- TargetF1≥.50, speed-red, historical42/18mapped/24unmeasured and repeated historical VAL exposure remain explicit. No intermediate CONFIRM; held still needs a later curator command.
- Next authorized stage is prediction-blind AI-assisted250 A→seal→B→seal→arbitration, then a separately registered silver OOF increment; same-AI strategies are not independent human annotation.
