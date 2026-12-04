# PR50 v3 — next experiment declaration BEFORE results

Baseline source e654a02: ensemble Span26/44/23/null, F1.4369747899, token1085/968/434/2477, FPR.2809869376. Semantic30/32. All are existing CI results, not local measurements. No held reads, matcher/evaluator changes, publication retry or main merge.

## Authorized diagnosis and independent class control

The user explicitly authorizes a deeper CI trace of the TWO already-failed frozen semantic cases (10/27). This is diagnostic only; no selector/trainer imports that trace/tool/fixture. Record every raw candidate, precision survivor, score/cut/margin, semantic-unit alignment, decoder primary/selected predictions and full frozen IoU matching. Publish a substantive #28 diagnosis BEFORE class decoder changes. Then author20 NEW multi-error development controls with varied numbers/entities/operator changes/scope/additions and supported clean context. Their labels are manually specified from construction, never predictions. Freeze them before CI selection. The original32 are not selection inputs and will be a post-freeze aggregate-only control again.

## Actual encoder replacement, not another tiny2 adapter

Choose pretrained `DeepPavlov/rubert-base-cased` (12 layers, hidden768), dynamically quantize Linear modules to signed int8/fbgemm; keep embeddings in float32, no unsupported all-int8 claim. Total delivered bundle (not just tensors) must be <=530,000,000 bytes. Provision in CI: resolve the upstream immutable commit BEFORE any task-data/metrics access, record source/license/file hashes and quantizer versions, safe weights-only offline reload. Later comparison MUST reuse that exact artifact SHA/revision, never re-resolve main. No original/quantized weight blob is added to Git.

The encoder is a genuinely different pretrained base, frozen for this feature-ablation comparison; it is NOT a claim that177M base tensors were task-fine-tuned. Use the SAME five honest per-token channels/retrieval/windows and last4 available attention layers. Fit fresh task heads on the SAME approved2584train+existing400-unit train-derived augmentation (not dev/semantic or unregistered data). Predeclare the existing3 HistGradientBoosting head grids, blend alpha.1/.25/.5, val-selected per-type cuts with positive margin, fixed current structured decoder initially; preserve dev28+new20. Select on valF1 at tokenFPR<=.35. The selected head must match a second independent Python-process fit exactly; validate exported/std-sklearn probabilities. Record all cells, not just winner. A lexical-only alpha0 may be reported as a control but cannot be an integrated replacement ensemble.

After freeze compare old/new actual runtime in ONE CI table: span/token raw counts, F1/FPR, dev, post-selection semantic counters, all unchanged benchmark scenarios cold and worst warmed. New weights integrate only for>=.02 absolute SpanF1 gain, no semantic regression, and no speed regression/failed50k or2M limits. Otherwise retain the delivered encoder and publish the actual negative, with candidate bundle/head/passport retained in CI. The session target is now valF1>=.47, tokenFPR<=.35; failed targets stay visible.

## FN/FP and data

Baseline FN23 =18 below per-type cut,4 joint selection,1 precision filtering,0 missing raw candidates. Baseline44FP =32addition/11number/1entity. Recheck these stages after the class fix; improve generation only for demonstrated missing types, not by treating every FN as absence. Registry remains approved data-v4.1.0. Existing CI audit found RAGTruth_ru6000pairs/7830 transferred/translated spans plus1500negative pairs, NOT12k manually verified Russian spans. A source not admitted by the approved registry is not silently trained; any extension requires separate train-only approval/provenance while val/held remain immutable. The encoder comparison keeps data identical to isolate encoder influence.

## Speed, no redefinition of gates

Keep the benchmark workloads, five warm samples below2M/one at2M, separate scenario workers and both .025/.8/45 and .03/1/60 gates. Document what the existing cold timer includes/excludes in docs/protocol.md without changing evaluation or labels. Report lexical cold as well. Profile CI timings before choosing startup/cache/import optimizations; the warm1k miss cannot automatically be blamed on startup, since it is already a warmed sample. No answer truncation, approximate features, missing-head fallback or cross-request user-text cache.
