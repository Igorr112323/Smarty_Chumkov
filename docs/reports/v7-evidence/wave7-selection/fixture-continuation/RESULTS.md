# WAVE7 — targeted selection repair, actual original FULL5

No completed encoder/lexical/IDF/teacher/meta retraining. Native candidates and evaluator unchanged. VAL/held CLOSED.

|Primary C.40 arm/control|SpanF1|actual tokenFPR|TP/FP/FN|Eligibility|
|---|---:|---:|---|---|
|GBM-plus-small-fusion-FULL5|0.366492147|0.307738095|70/99/143|control only|
|frozen-TV0-e6|0.369230769|0.313318452|72/105/141|control only|
|frozen-plus-clean-gate__fpr_budget|0.327455919|0.356547619|65/119/148|bounded|
|lexical-native-frozen|0.332493703|0.373139881|66/118/147|control only|
|matched-rebuilt-GBM-FULL5|0.325102881|0.350520833|79/194/134|control only|
|pairwise-localization__fpr_budget|0.303191489|0.324702381|57/106/156|bounded|
|pairwise-plus-clean-gate__fpr_budget|0.318181818|0.382291667|63/120/150|bounded|
|Historical GBM, DIFFERENT 3-fold, NOT PAIRED|0.371559633|0.376339286|reference|not a FULL5 control|

ACTUAL_ERROR_ANALYSIS_AND_NEXT_NEW_LEVERS__NO_RENEWED_CONSULTATION

The .35/.38 sensitivity and unrestricted rows remain in raw JSON; neither can rescue a primary policy that overshoots actual tokenFPR.40.
All matrices, own-A positive/competitor designs, gate input vectors, optimizer packets, policies, emissions, predictions and exact error examples stay native CI-only.
Intervals are conditional on frozen fitted heads/C-policies and observed TRAIN; not selection corrected or blind confirmation.
Legal/self new-input repair outcomes are separate; failures have null quality, not fabricated weak-model scores.
**Even an eligible winner does not authorize VAL: a NEW direct user command is mandatory. Held CLOSED.**
