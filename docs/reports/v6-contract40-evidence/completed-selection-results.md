# Contract40 · завершённая таблица19arms: OOF points, CIs и raw matrices

Первоначальный SELECT47545219874 **FAIL сохранён**; technical completion [47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) **SUCCESS**, attempt1@`e80373c668ad484415434a102d857cadaaf3c298`, job145794170119. [Receipt](../../../data/v6_contract40_completion_receipt.json), [exact CI report](completed-selection.json).

**Winner: `lexical_fuzzy_entities`**, maximum observed outer OOF F1 among tokenFPR≤.40. .35используется только при точном F1 tie, не как hardgate. F1 .372727 [.309795; .434968], tokenFPR .398785 [.336511; .458989]. ЦельF1≥.50 не достигнута; observed feasibility не гарантирует population FPR≤.40.

КонтрольF1 .352423 [.291219; .413223]. ΔF1 +.020304365238285937; paired95%CI [−.029353939350131905; +.07006103015303018], simultaneousBonferroni30 [−.057339556175368525; +.09896564745577774], Holm30p=1. Point gain≥.01 — да; statistically confirmed gain — нет. Никакой product promotion.

## Полная таблица, без удаления infeasible rows

| Arm | Span TP/FP/FN | Outer OOF F1 [document95%CI] | tokenFPR [document95%CI] | Point≤.40 |
|---|---|---|---|---|
| `common_control` | 80/161/133 | 0.352423 [0.291219; 0.413223] | 0.381092 [0.325027; 0.436938] | да |
| `native_lexical` | 83/161/130 | 0.363239 [0.301980; 0.423983] | 0.443545 [0.382885; 0.502626] | нет |
| `gold_hgb_w1` | 82/141/131 | 0.376147 [0.312634; 0.438356] | 0.458689 [0.396849; 0.517434] | нет |
| `gold_gbt_w1` | 90/176/123 | 0.375783 [0.315789; 0.435348] | 0.476458 [0.415476; 0.536473] | нет |
| `gold_gbt_w4` | 93/181/120 | 0.381930 [0.322440; 0.440750] | 0.495427 [0.436236; 0.553010] | нет |
| `synthetic800_gold_w1` | 85/141/128 | 0.387244 [0.324201; 0.449544] | 0.423902 [0.363291; 0.485227] | нет |
| `synthetic800_gold_w4` | 88/151/125 | 0.389381 [0.328018; 0.449244] | 0.438522 [0.376268; 0.499635] | нет |
| `rufacts_gold_w1` | 85/180/128 | 0.355649 [0.297240; 0.415254] | 0.520843 [0.460594; 0.579478] | нет |
| `rufacts_gold_w4` | 93/218/120 | 0.354962 [0.298448; 0.410649] | 0.561404 [0.503233; 0.617679] | нет |
| `rufacts_synthetic800_gold_w1` | 95/171/118 | 0.396660 [0.336066; 0.457256] | 0.501499 [0.439895; 0.561724] | нет |
| `rufacts_synthetic800_gold_w4` | 83/144/130 | 0.377273 [0.314351; 0.439817] | 0.441970 [0.380028; 0.502539] | нет |
| `MT750_gold_w4` | 97/177/116 | 0.398357 [0.338530; 0.458051] | 0.527665 [0.465346; 0.585997] | нет |
| `all_sources800_gold_w4` | 87/159/126 | 0.379085 [0.318386; 0.440002] | 0.455915 [0.391242; 0.517638] | нет |
| `lexical_context_compatibility` | 85/169/128 | 0.364026 [0.302186; 0.424893] | 0.436122 [0.377183; 0.493639] | нет |
| `lexical_fuzzy_entities` | 82/145/131 | 0.372727 [0.309795; 0.434968] | 0.398785 [0.336511; 0.458989] | да |
| `lexical_phrase_coverage` | 69/121/144 | 0.342432 [0.279302; 0.404093] | 0.349678 [0.286824; 0.411376] | да |
| `lexical_idf_overlap` | 75/117/138 | 0.370370 [0.306603; 0.432692] | 0.372395 [0.308355; 0.435634] | да |
| `lexical_all_four` | 83/135/130 | 0.385151 [0.321242; 0.447894] | 0.414080 [0.351351; 0.473653] | нет |
| `common_union_features` | 73/118/140 | 0.361386 [0.297870; 0.424390] | 0.361673 [0.299462; 0.422696] | да |

## Raw token/pair/fixed-fragment-candidate matrices

Все counts ниже — напрямую из того же CI JSON. Порядок **TP/FP/FN/TN**. У span-level нет finite negative-interval universe: **TN/FPR=null**, не0. В exact JSON сохранены также precision/recall/F1/denominators для всех уровней.

| Arm | Token TP/FP/FN/TN | Pair existence TP/FP/FN/TN | Fixed fragment candidate TP/FP/FN/TN |
|---|---|---|---|
| `common_control` | 4247/5083/3251/8255 | 121/115/74/241 | 79/161/333/5181 |
| `native_lexical` | 4473/5916/3025/7422 | 120/119/75/237 | 82/160/330/5182 |
| `gold_hgb_w1` | 4786/6118/2712/7220 | 117/106/78/250 | 80/141/332/5201 |
| `gold_gbt_w1` | 4860/6355/2638/6983 | 129/124/66/232 | 86/167/326/5175 |
| `gold_gbt_w4` | 5254/6608/2244/6730 | 134/140/61/216 | 89/181/323/5161 |
| `synthetic800_gold_w1` | 4797/5654/2701/7684 | 120/106/75/250 | 85/140/327/5202 |
| `synthetic800_gold_w4` | 4935/5849/2563/7489 | 121/118/74/238 | 87/151/325/5191 |
| `rufacts_gold_w1` | 4820/6947/2678/6391 | 123/140/72/216 | 83/178/329/5164 |
| `rufacts_gold_w4` | 5050/7488/2448/5850 | 141/164/54/192 | 89/214/323/5128 |
| `rufacts_synthetic800_gold_w1` | 5533/6689/1965/6649 | 132/123/63/233 | 92/166/320/5176 |
| `rufacts_synthetic800_gold_w4` | 4911/5895/2587/7443 | 123/102/72/254 | 81/144/331/5198 |
| `MT750_gold_w4` | 5416/7038/2082/6300 | 136/136/59/220 | 95/176/317/5166 |
| `all_sources800_gold_w4` | 4974/6081/2524/7257 | 121/115/74/241 | 84/152/328/5190 |
| `lexical_context_compatibility` | 4814/5817/2684/7521 | 131/118/64/238 | 83/169/329/5173 |
| `lexical_fuzzy_entities` | 4301/5319/3197/8019 | 116/108/79/248 | 81/144/331/5198 |
| `lexical_phrase_coverage` | 3582/4664/3916/8674 | 96/93/99/263 | 69/120/343/5222 |
| `lexical_idf_overlap` | 4144/4967/3354/8371 | 97/92/98/264 | 74/117/338/5225 |
| `lexical_all_four` | 4624/5523/2874/7815 | 115/101/80/255 | 81/135/331/5207 |
| `common_union_features` | 3858/4824/3640/8514 | 97/91/98/265 | 72/118/340/5224 |

## Parity, no-repeat и provenance

- **До первого нового fit** переэкспортирован `common_control/outer-0-inner` без fitting. Все4269head rows дали точно одинаковые предсказания до/после и с original independent interpreter, max|Δ|=0. Whole-bundle canonical numeric identity подтверждена. Source и re-exported modelSHA одинаковы: `d2afd87b33d8bc1150f2d460fe8020a696a16fa0425bfce680bef5027d321072`.
- Доведён только ранее зарегистрированный `common_union_features`:6inner/outer bundles+6exact refits. Это одна arm, не6новых recipes.108готовых bundles не переобучались. Assembled114fresh/114exact-refit bundles; первый abandoned unserialized bundle явно восстановлен, не выдан за сохранённую модель.
- Sole model change=`head.n_features` из actual matrix width123 вместо legacy78. Деревья/числа/параметры/link не менялись. Все6популяций совпали с initial preflight; lexical/gate/head массивы abandoned bundle reproduced elementwise exactly до соответствующих fits. SHA manifest исходного1500-file artifact не изменился.
- Input reader использовал те же CI-approved TRAIN bytes. VAL reference files не открывались; VAL numeric-cache payloads отбрасывались до десериализации, смешанный numeric cache был проверен SHA opaquely. Legacy PR-workflow воспроизводит старый canonical VAL отдельно; это не делает VAL untouched.
- No full-TRAIN fit, no final freeze, no intermediate CONFIRM, no VAL/held inference, no runtime promotion. Speed red/frozen; browser harness не ремонтировался.

## Uncertainty и доступ к raw evidence

Gold551/213spans,533document/source components; outer folds184/184/183. Threshold calibration — отдельный disjoint inner TRAIN fold. Bootstrap20000draws: source components seed20261204(primary), pairs seed20261203(sensitivity),30registered contrasts; Holm30 and simultaneous Bonferroni intervals. CI conditional on fitted models/policies/labels, не annotation noise/reselection или независимая population guarantee. Maximum over19 остаётся selection-optimistic.

Completion artifact **15950591778** (`v6-contract40-six-bundle-technical-completion`,46188443bytes), GitHub digest`sha256:747f62e0f2c12945c96894b2d1db6793e84f38ff8decfd14d602c4671bd3fed9`. Содержит `pair-counts.npz`, `pair-order.json`, `draw-weights.npz`,6новых fit/refit proofs, no-fit parity re-export и union predictions. Original108fits/18prediction files остаются в original artifact15946694085 с прежним digest; не скачаны локально. Public reportSHA`9697b465de7f3f41dd6b9cb8eb05b3f55e5f5757d415c97682f433c36f3f6ccb`.

[Historical42-row join](completed-historical.json) оставляет18conservative mappings и24unmeasured; это не complete exact-model rebaseline и не threshold-only bias experiment.

**Следующим — только обязательная QC-ablation**, отдельно измеряющая1300synthetic fixes (не путать counts с F1 effect);9endpoint corrections/residuals раскрыть отдельно. Silver250, nested stacking, single-final-retrain/freeze/VAL и обязательный доклад куратору ещё впереди.
