# P24 near-miss battery — own-C, adaptive, partial continuation

[Pre-registered battery](p24-c-gates-prereg.md), [token-source correction](p24-frozen-encoder-prereg.md), [boundary-snap C plan](p24-boundary-prereg.md). No new fit or inference; no P24 T, VAL, or held access. C folds are historical adaptive TRAIN development, not blind. C baseline is span **68/93/145**, token **4067/4463/3329/8977**, F1/FPR **.363636/.332068**. The user's 105 FP is outer-T; 27 positive FP is own-C. The P6 110 is a number of gold FN spans, not empty pair count.

## P1 — FP max-IoU

Bins are `[0,.1) / [.1,.3) / [.3,.4) / [.4,.5) / >=.5 collision`.

| C fold | all FP | FP on positive answers |
|---:|---|---|
| 0 | 15/4/2/1/0 | 1/4/2/1/0 |
| 1 | 10/2/1/0/0 | 1/2/1/0/0 |
| 2 | 18/3/0/1/0 | 0/3/0/1/0 |
| 3 | 12/3/0/1/0 | 2/3/0/1/0 |
| 4 | 16/2/1/1/0 | 1/2/1/1/0 |
| pooled | **71/14/4/4/0** | **5/14/4/4/0** |

8 FP in [.3,.5) ⇒ gate A passed. This is an oracle diagnostic, not evidence a gold-free snap can identify those FP.

## P2 — token artifact and gap

[Requested C-only token file](p24-frozen-upstream-encoder-own-c.json.gz), SHA256 `23c9ce2ee0f3735843f9ff78836dafc8302f1661086d386530e0ac1b9bcb9d98`, records exactly 551 C rows of the **upstream refit-A encoder** used by frozen; no text/gold. It is the W3 `DL` arm, not `stack_token_inner_OOF` and not the final GBM's candidate-level posterior. An earlier interim manifest called the source unavailable because the final native output has no per-token field; inspection of the producer located the authentic upstream scores. The distinction is essential: gap-decoded encoder is a different output policy from frozen native.

Using the saved own-C `DL__fpr_budget` threshold per fold, contiguous whitespace-word runs with up to k negative words included:

| Gap k | span TP/FP/FN | token TP/FP/FN/TN | SpanF1 | tokenFPR |
|---:|---|---|---:|---:|
| 0 | 77/577/136 | 4452/4716/2944/8724 | .177624 | .350893 |
| 1 | 84/399/129 | 4526/4813/2870/8627 | .241379 | .358110 |
| 2 | 84/327/129 | 4580/4903/2816/8537 | .269231 | .364807 |
| 3 | 81/293/132 | 4622/4972/2774/8468 | .275980 | .369940 |

No k beats frozen C F1 .363636; this **upstream-encoder gap measurement** fails the numeric B criterion. It does not establish a result for nonexistent final-GBM per-token posteriors or every other token scorer.

## P3 — fallback on frozen-empty pairs

Frozen silent on **390** C pairs, including **100** positive pairs holding **110** gold spans; clean pairs are retained when measuring FP. Actual saved, same-fold own-C GBM+small policy emitted on 53: span **16 TP / 37 FP / 94 FN**, token **750/1263/2028/7227**. ≥10 TP but not the predeclared clean-FP criterion FP≤TP, so GBM component of gate C fails. No P9, P16a or P17 own-C per-pair predictions/heads were saved in their aggregate runs; reconstructing them would require a prohibited new fit, so those rows are **N/A**, not zeros or negative gate results. Different-fold OOF outputs are not a substitute for the correct own-C policy.

## P4 — threshold pocket

P6 first-loss threshold bucket reconstructed exactly: 33 gold FN at nonempty frozen outputs with all IoU≥.5 candidates below the own-fold frozen threshold. Best matching candidate is within .02 below threshold for **0/33**; distance buckets `(0,.02],(.02,.05],(.05,.10],(.10,.20],>.20` are **0/1/0/3/29**. This is informational, not a new threshold candidate.

## Gate A policy: own-C measurement, conditional FULL5 pending

Two input-only alternatives, never gold-boundary snapping: expand span to intersecting whitespace-word boundaries or shrink to fully contained words. C selection chose `identity/shrink/identity/identity/identity` across folds. Pooled selected span **68/93/145**, token **4067/4462/3329/8978**, F1/FPR **.363636/.331994**; one span changed, F1 unchanged. Shrink is selected on fold 1 from a one-token-FP tie-break. Full C matrices in [JSON](p24-snap-c.json); prereg is [here](p24-boundary-prereg.md).

Conditional FULL5 is **not run**: the request simultaneously says not to open T on this step and requests T-based FULL5 after a passing gate. A separate clarification is needed before T; this is an incomplete branch, not a scientific negative or a winning result. VAL and held remain closed. P3 other-system gap remains unresolved under the no-fit constraint.

CI C battery `50124137926` job `154553859114`; token-source and gap `50125906654` job `154560048473`; snap C `50125032405` job `154557006453`. Each indicated job succeeded; workflow-level status includes unrelated jobs. Details [C JSON](p24-c-gates.json), [gap JSON](p24-encoder-gap-c.json).

## Subsequent authorized P24-A T closure

The user subsequently resolved the T authorization and allowed the fixed P24-A FULL5. It is now complete: [results and matrices](p24a-results.md), [access journal](p24a-access-journal.json), CI 50127498305 job 154565627221. Zero spans changed on T; same .369230769/.313318452 as frozen. The preceding pending-authorization sentence records the earlier state and is superseded. No VAL/held opened; P3 missing-system limitations remain.
