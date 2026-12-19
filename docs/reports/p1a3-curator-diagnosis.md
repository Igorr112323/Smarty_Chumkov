# P1A3 evidence: curator diagnosis, draft without new measurement

## Scope

This document interprets the committed P1A3 A/C evidence and the separately
reported historical W7/W8 outer-OOF results. It is not a new experiment, fit,
validation pass, held result or evidence of causality. The A anchor analysis is
not genuine head-OOF, and C-policy outcomes are own-C development numbers.

## Findings and limits

P1A3 `docs/reports/p1a3-ac-saved-evidence.md` authenticates six source archives
and reports 115 allowed A/C member opens in run 49601847023, with no new fit,
scorer inference or forbidden member opens. Its 551 unique A pairs contain 213
gold spans; 210 have an individually representable candidate and 201 have an
individual exact anchor. This is not a simultaneous recoverability ceiling.

For W8 own-C, TP/FP/FN = 68/86/145, SpanF1 0.37057220708446864,
tokenFPR 0.32083333333333336. Pair-existence TP/FP/FN/TN = 94/60/101/296,
positive/clean pairs = 195/356; clean FP spans = 60 and positive-answer FP
spans = 26. These are *C development*, not the 5-fold outer-T OOF estimate.
The historical W8 outer-OOF result is 69/101/144, SpanF1 0.360313316 and
actual tokenFPR 0.307366071; original frozen is 72/105/141,
SpanF1 0.369230769 and tokenFPR 0.313318452.

For the C counts alone, the purely arithmetic counterfactual that removes all
60 clean FP spans without changing anything else yields
136 / (136 + 26 + 145) = 0.44299674267100975. This is not an attainable
policy, a causal result, an outer-OOF estimate, or an upper bound on an
intervention that also changes TP/FN. Under that hypothetical fixed residual
FP=26, reaching 0.50 would require at least 80 TP out of 213 gold, i.e. +12
relative to the 68 C TPs. This arithmetic does not say *how* to obtain them
or predict tokenFPR.

The positive-answer pair-existence FN count of 101 indicates missed positive
answers in the C development snapshot. P1A3 does not identify the full
first-loss stage for each missing gold span: saved seven-counts do not contain
candidate ranks, coordinates or span-identity transitions. A-head OOF,
simultaneous decoder ceiling and C candidate-score diagnostics are null.
The evidence does not establish whether the most useful next change is the
candidate ranker, answer gate, count cap, boundaries or the training objective.

## Recommended next lever and decision order

Prioritize recovery of additional correct spans on positive answers while
measuring added false positives and actual token FPR, not clean abstention
alone. The first discriminator should be the pre-specified paired W8
frozen-policy count-cap intervention CONFIGS[0] to CONFIGS[4], same scorer,
threshold and gate, using source-bound C-only seven-counts. This asks whether
multi-span decoding supplies recoverable TPs and at what FP/tokenFP cost; it
is a diagnostic development comparison, not a substitute for outer-OOF or a
claim that an additional span will help.

If a valid count-level diagnostic supplies insufficient evidence of recovery,
it does not itself identify a uniquely superior learned head. A subsequent
5-fold experiment should test a specifically preregistered positive-answer
ranking/localization objective against the frozen paired control and report
raw fold matrices, provenance, recovery records and all regressions. No claim
that this exact arm reaches .372, .45 or .50 can be made from current evidence.
No VAL or held access is required for this recommendation.

## Historical CI VAL and current safety issue

P0B GO4 terminal report records automatic PR metrics run 49411037700: the
`development` job executed a VAL gate and failed, while `held-acceptance` was
skipped. The older `data-quality` step calls `freeze_data.py`, which also
reads/constructs VAL; therefore disabling only the final VAL gate is not an
adequate prohibition on automatic VAL access. The development job additionally
runs VAL threshold, precision and per-type sweeps. Its condition currently
allows automatic PR events. The held job also has a manual dispatch path;
the current instruction closes held without exception.

No CI modification is represented as complete in this draft. A safe change
must cut every automatic VAL path, close held execution, retain relevant
non-VAL checks with explicit coverage tests, restore semantic test coverage,
and accommodate existing structural guards without reporting failures as
passes. No current P1B0C runner has been created, so P1B0C remains blocked,
not completed. No new result has been collected.
