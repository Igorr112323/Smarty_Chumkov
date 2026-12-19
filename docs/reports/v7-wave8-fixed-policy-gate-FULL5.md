# WAVE8 — fixed original policy + saved gate: actual complete FULL5

[Run 49266076106, attempt 1](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49266076106)
completed **SUCCESS** at `d1d5a1c303bad4e02bbd9ac28a6f8595116880ad`.
Plan SHA256: `ed3b42729ed5f4ff15a3c916126655a18e3565e9cd1a583aeb3eaf4eebcc420f`.
The native execution clock reports 2026-12-14. Green execution means a complete
measured experiment, **not an improved champion or VAL permission**.

This is the actually executed next wave after the direct command, not a request
for further agreement. WAVE7's complete negative verdict remains unchanged.

## Result

| Primary arm / paired control | SpanF1 | Actual tokenFPR | Span TP/FP/FN |
|---|---:|---:|---|
| Fixed frozen policy + saved gate | **0.360313316** | **0.307366071** | 69/101/144 |
| Unchanged frozen TV0/e6 | 0.369230769 | 0.313318452 | 72/105/141 |
| Unchanged GBM+small FULL5 | 0.366492147 | 0.307738095 | 70/99/143 |
| Previous WAVE7 joint frozen+gate | 0.327455919 | 0.356547619 | 65/119/148 |

**NEGATIVE quality verdict:** 0.360313316 is below 0.372 and below both requested
strong controls. The existing champion remains frozen TV0/e6 `0.369230769`.
The historical GBM `0.371559633` is still the DIFFERENT three-fold **unpaired**
reference, not a same-fold control or a newly passed target.

Compared with the unchanged frozen baseline, fixed-policy gating removed
**4 FP but also 3 TP**, adding 3 FN; tokenFP decreased 4211 → 4131. This exactly
satisfies the intended per-answer subset/non-increasing FP/FPR invariant, but
the recall cost outweighs the precision gain for SpanF1. This is an observed
TRAIN-development result, not proof of a population-level causal bottleneck.

C chose gate threshold 0.4 for outer 0–3 and no gate for outer 4. No choice used T;
base threshold/NMS/count/min-length policy remained the original frozen policy.

## Paired uncertainty

20,000 whole-source-component draws, seed 20261203; three preregistered
contrasts, conditional on saved heads/C policies and repeatedly exposed TRAIN.
These intervals are NOT selection-corrected or independent blind evidence.

| Control | SpanF1 delta | Marginal paired 95% CI | Holm p across 3 |
|---|---:|---|---:|
| Frozen TV0/e6 | −0.008917453 | [−0.025805750, 0.003854328] | 0.465776711 |
| GBM+small | −0.006178831 | [−0.053396836, 0.040276559] | 0.797610119 |
| Previous WAVE7 joint frozen+gate | +0.032857397 | [0.006406501, 0.061001291] | 0.051447428 |

Bonferroni simultaneous intervals and raw conditional bootstrap fields are in
the result JSON. No multiplicity-adjusted superiority or blind generalization
claim is made from the improvement over WAVE7's weaker joint-search arm.

## What actually ran

- All 551 original TRAIN pairs / all 213 gold spans, original outer 0–4 A/C/T.
- **0 new fits, 0 new optimizer updates, 0 new encoder inference.** Recomputed
  gate probabilities only from saved base-excluded/refit-A features.
- Adopted all five actual WAVE7 gates, auditing **2000 original committed gate
  updates**, actual tensors, own-A statistics and every C/T gate probability.
  Original native fit/Adam/RNG packets are retained; no completed fit replay.
- Reauthenticated original mixed-emission sources/exclusions and frozen C-grid/
  policy/T predictions. Rebuilt all ten gate choices' per-pair C seven-counts,
  exact C-only choice, saved files and all original T count vectors.
- Proved each T answer retains exactly its original frozen predictions or
  abstains wholly, with per-pair TP/FP/tokenFP non-increase. No candidate edits,
  invented spans, boundary normalization or additional decoder/threshold search.
- Saved raw count matrices, row orders, policies, adopted parameter heads,
  exact error examples and access journals in native artifact **16739813923**
  (`v7-wave8-fixed-policy-gate-FULL5`, 5,757,006 bytes,
  ZIP SHA256 `b8f07aeb50da23422f946f2a16bd4ba99ad0d69be7e1f3a20da4ee2625223145`).
  **No native raw payload was downloaded locally.**

## Actual error analysis and stopping claims

144 FN: 141 have native IoU ≥ 0.5 support, 132 an exact native candidate;
3 have no native candidate reaching 0.5. FP 101: 77 on gold-clean answers,
22 boundary-overlap below 0.5, 2 background and 0 already-matched-gold duplicates.
These identities were not imported as a shared own-A training set. Candidate
availability does not prove the saved features can distinguish truth from error;
no human ceiling, annotation limit or causal data bottleneck has been measured.

The completed pairwise/localization objective and both gate-selection policies
are not blindly replayed. A genuinely new own-A answer/set likelihood with an
explicit null decision would be a different future objective, not an experiment
already performed here. No success is claimed for that hypothesis. Original
legal stays accepted final TECHNICAL FAIL/null; original self stays its actual
score-QC failure/null in the [common WAVE7 collector](v7-evidence/wave7-selection/fixture-continuation/campaign-terminal.json).
Neither branch was retried, relaxed or substituted.

## Evidence and closed data

- [Actual result and fold/raw-head audit aggregates](v7-evidence/wave8-fixed-policy-gate/fixed-policy-result.json).
- [Native run/jobs/artifact and SHA-framed publication authentication](v7-evidence/wave8-fixed-policy-gate/authentication.json).
- [Local metadata/publication/source validation](v7-evidence/wave8-fixed-policy-gate/evidence-validation.json).
- [One-dispatch receipt](v7-evidence/wave8-fixed-policy-gate/start-receipt.json).
- [51-test preflight](v7-evidence/wave8-fixed-policy-gate/preflight.json): includes the original
  90-case suite passing in both inherited SHA modes, and authored 400-commit gate
  adoption / T-gold invariance.
- [Registered zero-fit protocol](../protocol/v7-wave8-fixed-policy-gate.md).

**VAL and held remain CLOSED.** No new arm passed the strict complete
`SpanF1 > 0.372 @ actual tokenFPR ≤ 0.40` rule; even a passed arm would require a
NEW direct VAL command. No release, all-551 refit, new production routing,
human annotation or legal review is represented as completed.
