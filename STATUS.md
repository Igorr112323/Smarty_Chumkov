# Проект 117812 — подтверждённое состояние

Снимок исходного кода: `8567c8f45deb8e6d0cecd7dab0ec31e9cbb5c489`. Это snapshot CI, а не обещание достижения целей.

Числа ниже взяты только из Actions-артефактов этого SHA. NOT VERIFIED означает отсутствие подтверждения, не успех. Val не закрывает held-метрики. Архивные отчёты не являются актуальной сдачей.

| Метрика | Цель | CI-результат | Статус | Run |
|---|---|---|---|---|
| M1 | span F1 ≥ 0.55 | 0.321429 | FAIL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M2 | token F1 ≥ 0.58 | 0.645503 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M3 | answer F1 ≥ 0.65 | 0.714286 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M4 | token FPR ≤ 0.35 | 0.302177 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M5 | answer FPR ≤ 0.30 | 0.163462 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M6 | fragment FPR ≤ 0.20 | 0.034911 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144942) |
| M7 | semantic 32/32 | 8/32; clean 8/8; errors 0/24 | FAIL (acceptance) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144969) |
| M8 | calibration max/LOO ≤ 0.15 | not measured by CI for this commit | NOT VERIFIED | — |
| M9 | 5 honest per-token features | not measured by CI for this commit | NOT VERIFIED | — |
| M10 | 1k, both backends ≤ 0.025 s | lexical/answer-1000: 0.062028 s; model/answer-1000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144938) |
| M11 | 50k, both backends ≤ 0.8 s | lexical/answer-50000: timeout; model/answer-50000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144938) |
| M12 | 2M scenarios, both backends ≤ 45 s | lexical/answer-2000000: timeout; lexical/document-2000000-short-answer: 11.214347 s; lexical/document-2000000-answer-2000000: timeout; model/answer-2000000: error; model/document-2000000-short-answer: error; model/document-2000000-answer-2000000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144938) |
| M13 | 2M+1 → 4xx | not measured by CI for this commit | NOT VERIFIED | — |
| M14 | wrong type → controlled 4xx | not measured by CI for this commit | NOT VERIFIED | — |
| M15 | monotonic confidence | not measured by CI for this commit | NOT VERIFIED | — |
| M16 | ZIP ≤ 600000 bytes, deterministic + SHA + retrain cycle | ZIP 192306 bytes; SHA/pin match; retrain cycle not verified | PARTIAL (packaging) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144982) |
| M17 | model_head + clean-clone model CLI | not measured by CI for this commit | NOT VERIFIED | — |
| M18 | Windows exe ≤ 9000000 bytes, deterministic + smoke | 7124920 bytes; lexical smoke pass; deterministic not measured; model not verified | PARTIAL (Windows) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177144934) |
| M19 | strict QC + disjoint frozen active data | strict QC pass; held: 351 pairs, train: 2584 pairs, val: 150 pairs | PASS (structural data only) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47177127546) |
| M20 | all documentation figures from CI | not measured by CI for this commit | NOT VERIFIED | — |
