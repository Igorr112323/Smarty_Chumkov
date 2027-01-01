# Wave 69 — plan revision 5 (span widening on the delivered detector; gates unchanged)

Frozen 2027-01-01 UTC, before any revision-5 measurement. Train-only facts used (recorded, no metric
of a variant seen): delivered rule53 on the 551-row core gives coverage TP 136 / FP 124 / FN 77
(F1 0.5751), tokens TP 5153 / FP 4638 / FN 2345 / TN 8700 (F1 0.5961, FPR 0.3477), answers
TP 145 / FP 102 / FN 50 / TN 254 (F1 0.6561, FPR 0.2865). Its 4 638 false-positive tokens come
almost entirely from the 102 flagged clean answers (≈45 tokens each); its spans inside positive
answers add almost none. Flagging *every* clean pair would add 10 891 negative tokens. Therefore the
FPR budget is spent by clean-pair flags, not by how wide a span is inside a truly bad answer — an
oracle pair decision with whole-answer spans would give tokens 0.8597/0.1835, coverage 1.0, answers 1.0.
Coverage is the gate the delivered detector misses on the measured deferred part (0.477679 < 0.50).

## Variants (measured, no extension after results)

Both start from the delivered rule53 predictor (`tools.rule53.transform` on the frozen 0.2.3 raw
output) and only change the span of already-flagged pairs:

| id | rule |
|---|---|
| E1 | if `max risk ≥ τ`: replace the span by the whole answer; else keep rule53's span |
| E2 | if `max risk ≥ τ`: replace the span by the union of the answer's sentences that intersect rule53's span (sentence snapping); else keep rule53's span |
| E0 | delivered rule53 unchanged (baseline row) |

τ chosen on C from `0.82, 0.86, 0.90, 0.94, 0.98` (rule53's risk scale) by the feasibility-first rule
of plan3 (token FPR ≤ 0.30, answer FPR ≤ 0.30, then maximise `min(coverage F1, token F1, answer F1)`);
the same τ is used on T. Folds, schemes, gates and reporting rules: unchanged (plan.md §5).

## Why this is not metric-peeking

The rule adds no learned weight and no new feature; it uses the delivered detector's own calibrated
risk and the measured shape of gold spans (213/213 gold spans are covered by their whole answer).
The only free parameter is τ, chosen on the calibration partition and reported per fold.
