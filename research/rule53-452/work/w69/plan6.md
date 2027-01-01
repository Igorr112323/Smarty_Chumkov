# Wave 69 — plan revision 6 (canonicalised-support veto; gates unchanged)

Frozen 2027-01-01 UTC, before any revision-6 measurement. Train-only facts (no variant metric seen):
rev-5 measured E0 baseline coverage 0.5751 / tokens 0.5961 / FPR 0.3477 / answers 0.6561; widening to
the whole answer (E1) raises coverage to 0.6709 and token F1 to 0.6059 but pushes token FPR to 0.4992,
i.e. the FPR budget is consumed by the 102 clean answers that the delivered detector flags. False
positives inside truly bad answers are negligible. The deferred measurement shows the same saturation
(FPR 0.375568 with F1 0.484765). Therefore no widening can be accepted until clean-answer flags are
vetoed on evidence, not on span size.

## Hypothesis

Most flagged clean answers are faithful paraphrases whose content IS in the document, but the delivered
support test misses them because (a) numerals are compared as strings ("68 миллионов" vs "68 000 000",
"13 октября 2026" vs "13.10.2026", comma/dot decimals), and (b) entity forms differ by case ending or
initial. A canonicalised support test over the flagged span should veto those flags.

## Model (frozen, added as a post-pass over the delivered rule53 output; no new fitted weight except v)

`support(span) = matched_content_tokens / content_tokens` where a span token is matched if its stem is
in the document stem set, or one of its numerals equals a document numeral after canonicalisation
(thousand separators, decimal comma, `млн/тыс/млрд` multipliers, month names ↔ month numbers,
`гг?\.` suffixes), or its char-3-gram Jaccard against a document word with the same 4-char prefix is
≥ 0.80. Content tokens exclude the frozen stop list of `candmodel.STOP`.

| id | rule |
|---|---|
| F1 | veto (return no spans) if a flagged answer's rule53 span support ≥ v |
| F2 | F1, then sentence-snap the surviving span |
| F3 | F1, then widen the surviving span to the whole answer |
| F0 | delivered rule53 unchanged (baseline) |

Grid: v ∈ {0.80, 0.85, 0.90, 0.95, 1.01}, where 1.01 means "veto off". v chosen on C by the
feasibility-first rule of plan3 (token FPR ≤ 0.30, answer FPR ≤ 0.30, then maximise
`min(coverage F1, token F1, answer F1)`) and then applied unchanged to T.

Gates, folds, schemes and reporting: unchanged (plan.md §5). Nothing is measured on val, held, M7, M8.
