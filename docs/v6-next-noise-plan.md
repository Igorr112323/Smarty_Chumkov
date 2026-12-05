# V6-N — preregistered uncertainty reanalysis of closed Phase S

Before new curriculum/per-type fits, reanalyse only the existing frozen Phase-S
predictions (run47513062018@6291d02/artifact15930378851). Do not rerun Phase S,
fit a model, select a new threshold, touch held or infer a new candidate. The
successful coordinate preparation47511311367 supplies unchanged corrected VAL.

## Sampling /tests /detectability, fixed before computation

-20 000 pair-block nonparametric resamples, seed20261203; each draw has150
pairs sampled with replacement, keeping all spans/predictions/tokens per pair.
Same draw weights for all arms. Point SpanF1 and tokenFPR from summed unchanged
per-pair protocol counts, verified against every published full-VAL matrix.
-95% percentile intervals (linear quantiles) for points and **paired deltas**.
The policies/models remain fixed. This is composition uncertainty conditional on
selected policies/gold, NOT nested training/selection uncertainty or independent
generalization, and NOT a correction of VAL selection optimism.
-Primary family: **11 new interventions**, not13negative experiments: Phase S
contains13arms INCLUDING original-reference and coordinate-control arms. The
latter two are controls and must not be counted as negative interventions.
For each new intervention test two-sided H0ΔSpanF1=0 using centered bootstrap
`(1 + count(abs(D*−Dobs)>=abs(Dobs)))/(B+1)`, then Holm FWER.05 across11.
Report unadjusted p/95% paired CI AND adjusted p, plus Bonferroni simultaneous
95% CIs. Classify significantly worse only with negative point+Holm p<.05.
-Secondary tokenFPR family: same11comparisons, separately Holm-corrected and
clearly secondary. Lower FPR is beneficial; it does not override SpanF1 loss.
No claim of overall22-comparison primary control. Identical-control difference
is shown as0 but is not evidence that arbitrary small gains are detectable.
-Detectability: per-arm paired-difference bootstrap SE and approximate local
MDE=(z.975+z.80)*SE for two-sided alpha.05/80% power. Also show a **distinct**
control-only independent-equal-precision MDE using sqrt(2)*SE(control). There is
no universal MDE of two models without specifying their covariance/alternative.
These are Wald/local-shift approximations, not guaranteed power from49spans.
-No stratification/post-hoc exclusion or token/span-independent bootstrap.
Preserve zero-denominator=0 metric convention and disclose count of such draws.
Add document/component cluster-bootstrap sensitivity with same20 000draws;
report component sizes and potentially different pair counts per cluster draw.
-No inference of equivalence from failure to reject. Replace categorical
«13/13negative» with exact point-direction and significant/indistinguishable
counts under both unadjusted and preregistered multiplicity-aware rules.

All real-data calculations occur in first-attempt manual CI. Save numerical
per-pair count arrays, pair order and bootstrap weights in artifacts; public
aggregate JSON contains no document/answer text. An exact terminal receipt
closes this analysis, including failures; infrastructure amendment must not
silently depend on results. New data/model experiments receive a separate
prospective protocol. Stage2/held point+CI template is prepared now, not held
permission. Product defaults/old receipts and PR50 draft status are unchanged.
