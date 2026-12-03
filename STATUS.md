# Проект 117812 — подтверждённое состояние

Снимок исходного кода: `a3f2b6b64c6fa087fe20ee131a8e55da0ab5afda`. Это snapshot CI, а не обещание достижения целей.

Числа ниже взяты только из Actions-артефактов этого SHA. NOT VERIFIED означает отсутствие подтверждения, не успех. Val не закрывает held-метрики. Архивные отчёты не являются актуальной сдачей.

| Метрика | Цель | CI-результат | Статус | Run |
|---|---|---|---|---|
| M1 | span F1 ≥ 0.55 | 0.321429 | FAIL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M2 | token F1 ≥ 0.58 | 0.645503 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M3 | answer F1 ≥ 0.65 | 0.714286 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M4 | token FPR ≤ 0.35 | 0.302177 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M5 | answer FPR ≤ 0.30 | 0.163462 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M6 | fragment FPR ≤ 0.20 | 0.034911 | PARTIAL (val only; not closed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M7 | semantic 32/32 | 8/32; clean 8/8; errors 0/24 | FAIL (acceptance) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104930) |
| M8 | calibration max/LOO ≤ 0.15 | not measured by CI for this commit | NOT VERIFIED | — |
| M9 | 5 honest per-token features | not measured by CI for this commit | NOT VERIFIED | — |
| M10 | 1k, both backends ≤ 0.025 s | lexical/answer-1000: 0.060566 s; model/answer-1000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104785) |
| M11 | 50k, both backends ≤ 0.8 s | lexical/answer-50000: timeout; model/answer-50000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104785) |
| M12 | 2M scenarios, both backends ≤ 45 s | lexical/answer-2000000: timeout; lexical/document-2000000-short-answer: 11.044605 s; lexical/document-2000000-answer-2000000: timeout; model/answer-2000000: error; model/document-2000000-short-answer: error; model/document-2000000-answer-2000000: error | FAIL (speed) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104785) |
| M13 | 2M+1 → 4xx | not measured by CI for this commit | NOT VERIFIED | — |
| M14 | wrong type → controlled 4xx | not measured by CI for this commit | NOT VERIFIED | — |
| M15 | monotonic confidence | not measured by CI for this commit | NOT VERIFIED | — |
| M16 | ZIP ≤ 600000 bytes, deterministic + SHA + retrain cycle | ZIP 192491 bytes; SHA/pin match; full runtime retrain not verified; scratch encoder component repeat verified (not full runtime) | PARTIAL (packaging) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104904) · [encoder](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192196289) |
| M17 | model_head + clean-clone model CLI | not measured by CI for this commit | NOT VERIFIED | — |
| M18 | Windows exe ≤ 9000000 bytes, deterministic + smoke | 7125052 bytes; lexical smoke pass; deterministic True; model not verified | PARTIAL (Windows) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104932) |
| M19 | strict QC + disjoint frozen active data | strict QC pass; train: 2584 pairs, val: 150 pairs | PARTIAL (structural data only) | [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192104848) |
| M20 | all documentation figures from CI | not measured by CI for this commit | NOT VERIFIED | — |
