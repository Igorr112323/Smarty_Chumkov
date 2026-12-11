# AI-assisted silver250 — explicit adaptation of guide v1

This is a **new** curator-authorized AI-assisted annotation route. External human
A/B reviewers will not arrive and are not prerequisites. Keep the original
`new-gold-v6-guide.md`, packets, no-LLM attestations and human importer unchanged;
this work cannot be imported as if it met their human-independence conditions.

## Semantics retained from guide v1

Read the full provided document, question if present, and immutable answer.
Annotate **all** unsupported/distorted factual claims. Choose the minimal
**complete false clause**, including the necessary predicate/arguments/qualifier;
not a single mutation token, not a whole multi-claim answer when other claims
are correct. Include neither adjacent supported clauses nor gratuitous outer
whitespace. Types are `number`, `temporal`, `entity`, `scope`, `omission`,
`contradiction`, `unsupported_addition` with the original guide's distinctions.
Aliases, morphology, paraphrase and omitted unasserted facts are not hallucination
by themselves. Missing source words alone are not proof of falsehood.

Offsets are exact inclusive Unicode code points in unchanged `model_output`;
`text == answer[start:end+1]`. Do not normalize answer or document. Supply a
reason for every clean/positive decision, source evidence when applicable, and
an explicit uncertainty reason instead of treating unfinished work as clean.
The sealed final TRAIN candidate needs a resolved decision for all250; a real
unresolved case must be disclosed and block the complete250 admission, not be
silently dropped or assigned a fabricated confident label.

## Two strategies, no false independence claim

- **A — document-first entailment:** read the full document, inventory its facts,
  then align every answer clause to supported/contradictory/absent evidence.
  Work in the stable A order. Save complete labels/rationale and seal bytes/SHA
  before starting B.
- **B — answer-first adversarial check:** use a different, reversed/hash-salted
  order. Decompose answer claims first, then actively seek document evidence
  that could make each claim true; distinguish contradiction from mere absent
  wording and check scope/conditions/dates. Do not reopen A's file, old labels,
  model predictions or curator mutation/weak-reference lineage before sealing B.
- The **same assistant** performs both. It may retain conversational memory;
  these are not independent samplers or human reviewers. A seal proves bytes/
  chronology, not cognitive independence. Method/provenance are `ai_assisted`;
  genuine human-label count stays0. Do not report human κ or human agreement.
- After both seals, compare boundaries, types and clean/positive decisions in CI.
  Retain exact before-A/before-B label SHA and every discrepancy. Arbitration
  rereads document+answer, records final spans, reason code and explanation for
  **every** discrepancy; label consistency or majority votes are not truth.
  Report descriptive same-AI cross-strategy agreement with this limitation.

## Blindness, provenance, exposure and admission

Inputs have only `annotation_id,input_sha256,document_text,model_output,question_text`.
No predictions, old spans, weak references, intended mechanical stratum or source
lineage is supplied to the annotation passes. These250 come from already exposed
TRAIN sources (125 controlled new answers;125 natural generated-RAG/MT), so no
pass or arbitration can make them independent evaluation data. The new route
uses all250 as **candidate TRAIN-only silver**, not the old unapplied100/150
human allocation proposal. No human-origin reference is overwritten.

Keep private files and key under `.private/v6-auto/`; publish only aggregate
counts/hashes and ciphertext. No plaintext annotations or source snippets in
Git/issues/viewer. The QC-only plan exports blind inputs but does not annotate,
measure agreement, admit TRAIN, fit a silver arm or claim an F1 improvement.
Those later operations need their own sealed input/source/lineage registration.

The separately registered silver arm uses fixed0.2 row weight relative to gold1,
removes exact duplicate weak TRAIN observations rather than adding conflicting
copies, and excludes source/donor/ancestor components in **every** inner/outer fit.
Measure its OOF increment against its matched no-silver control with CI. Negative
or zero gains are valid results. AI annotation quality is not independently
validated by evaluating the detector on these same silver labels.
