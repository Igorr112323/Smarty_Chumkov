# P26 one authorized VAL measurement

[Profile](p26-val-profile.md) fixed in commit `e66efa7`: threshold .65 from pooled own-C. [C reproduction](p26-c-reproduction.json): exact match per fold and pooled against P25 for P26 and frozen; GBM on frozen-empty exactly matches P24 per-fold. Full GBM C independently published aggregate unavailable. Separately [C inference check](p26-inference-c-check.json) matches native scores and predictions on one C pair per fold, not every C inference. C CI 50134324390 job 154589703700; C inference CI 50136200515 job 154596305769. C-only initial 50135166209 was stopped before VAL by inherited offline setting and mechanically repaired.

[Authorized one-shot VAL run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50136890721), job 154598739880 succeeded, as did persistence; workflow has unrelated failures. [Machine aggregate](p26-val-result.json), [access journal](p26-val-access-journal.jsonl), [source model SHA members](p26-source-preflight.json). Mechanical C canary passed; feature input read-then-filter: 150 admitted, 4585 nonselected dropped; exact VAL member SHA and five C fold member SHA recorded. Original SHA256(document_text) mod 5 routing, same model-fold for all three arms. No new fit, no VAL selection, no second VAL profile, held closed.

## Pooled raw matrices

Span TP/FP/FN (TN N/A); token and answer TP/FP/FN/TN. 150 pairs, 49 gold spans.

| Arm | Span | Token | Answer | SpanF1 | tokenFPR |
|---|---|---|---|---:|---:|
| P26 | 15/34/34 | 1014/1217/505/2228 | 27/22/19/82 | 0.306122449 | 0.353265602 |
| frozen | 11/28/38 | 755/1031/764/2414 | 22/17/24/87 | 0.250000000 | 0.299274311 |
| GBM+small | 17/33/32 | 1065/1315/454/2130 | 27/23/19/81 | 0.343434343 | 0.381712627 |

Paired point ΔF1/ΔFPR P26 vs frozen **+.056122449/+.053991292**, vs GBM+small **−.037311894/−.028447025**. These are not confidence intervals. P26's .306122449 does not exceed .372 at FPR .353265602, so this registered fixed profile has a negative VAL result; no post-VAL tuning or repeat. P25 .375/.327158 remains adaptive TRAIN development.

**VAL is historically reused/exposed**, including the previously reported ≈.44; the historical figure is not this run, and this one-shot VAL result is not an independent blind test. Held remains closed.

## Routed-fold raw counts

| Fold | Arm | Span | Token | Answer |
|---|---|---|---|---|
| 0 | P26 | 5/13/10 | 268/586/129/342 | 11/7/3/21 |
| 0 | frozen | 4/12/11 | 227/520/170/408 | 10/6/4/22 |
| 0 | GBM+small | 8/12/7 | 341/583/56/345 | 13/7/1/21 |
| 1 | P26 | 4/6/7 | 364/206/148/262 | 6/4/3/11 |
| 1 | frozen | 3/3/8 | 283/131/229/337 | 4/2/5/13 |
| 1 | GBM+small | 4/7/7 | 364/223/148/245 | 6/5/3/10 |
| 2 | P26 | 1/4/4 | 67/71/37/655 | 1/4/4/17 |
| 2 | frozen | 1/4/4 | 67/71/37/655 | 1/4/4/17 |
| 2 | GBM+small | 1/5/4 | 67/210/37/516 | 1/5/4/16 |
| 3 | P26 | 3/5/4 | 155/121/103/433 | 3/5/4/14 |
| 3 | frozen | 1/3/6 | 18/76/240/478 | 1/3/6/16 |
| 3 | GBM+small | 2/5/5 | 137/106/121/448 | 2/5/5/14 |
| 4 | P26 | 2/6/9 | 160/233/88/536 | 6/2/5/19 |
| 4 | frozen | 2/6/9 | 160/233/88/536 | 6/2/5/19 |
| 4 | GBM+small | 2/4/9 | 156/193/92/576 | 5/1/6/20 |
