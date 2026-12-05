# mFAVA reference for new V6 auxiliary work

This is a **prospective auxiliary-source reference**, not a reconstruction of
instructions given to historical RusHallu/mFAVA annotators or the absent A/B
reviewers. Do not backdate it or use model errors to reinterpret old labels.

## Verified identity and annotation origin

Primary source:
[WorldHellow/mHallucinations-LLM@41a57fd](https://github.com/WorldHellow/mHallucinations-LLM/tree/41a57fdfce79e05bfa8a943ff4e92517c6b9309d).
The primary README distinguishes MT training data, LLM silver evaluation and
human gold for five languages. Its Russian file is under
`datasets/hallucination_detection/gold-languages/russian/`. The local
`Dataset/mFAVA_ru/test.json` is the **combined five-language gold file**, not
267 Russian-only rows: CI47502932121 verifies its Git blob identity
`5ceadcb8d156b89782f9386614cdaa1c5de5dedd` against the immutable upstream blob.
It contains 1411 records, 267 with `language=russian`, and separate
`gold_annotations` / `silver_annotations` fields. The new adapter uses **only
`gold_annotations`**. LLM generation of the response is not the origin of its
human gold labels; conversely silver/MT labels must not be called human.

Named individual annotators, their full original guide and per-record
adjudication are not supplied in the primary GitHub tree. Do not invent them.
The [Masader catalog](https://github.com/ARBML/masader/blob/7fc471dd93b46df1ee2b18d3d9e046155061e743/datasets/mfava.json)
reports CC-BY4, but no LICENSE file is present in the primary repository and the
primary HF license card has not been independently retrieved in this sandbox.
This is a rights limitation, not an assertion of unrestricted reuse.

## Source boundary/type contract

The primary
[evaluation script](https://github.com/WorldHellow/mHallucinations-LLM/blob/41a57fdfce79e05bfa8a943ff4e92517c6b9309d/scripts/inference/evaluation_script.py#L30-L39)
uses six hallucination types:

| Source tag | V6 source handling |
|---|---|
| `entity` | retain as original source error type |
| `relation` | retain; not automatically equivalent to contradiction |
| `invented` | retain |
| `contradictory` | retain |
| `unverifiable` | retain |
| `subjective` | retain; historical local converters dropped it |

The source tags, not our model predictions or a containing sentence/clause,
define the human reference boundaries. The new tag walker tracks exact character
positions in the untagged annotation and requires that complete string to equal
raw `generated_text`. It retains one-character labels, repeated-substring
positions and source whitespace; it rejects unknown/unbalanced/empty tags and
text disagreement rather than falling back to `str.find`. Recognized historical
tag misspellings have an explicit fixed alias table with source spelling kept.
Every converted label has inclusive first/last Unicode-character indices and
its exact output-text slice. No C1 clause expansion is applied to human probe
labels. Bounds/text correctness is not proof of semantic annotation agreement.

The six source classes and the product's seven classes are **not an approved
semantic crosswalk**. Boundary/token/pair metrics can be compared; type accuracy
is explicitly null for the original-human reference. Full historical semantic
criteria are not derivable from six names in code. Any later crosswalk/criterion
change needs a prospective reviewer decision, not an automatic relabel.

## Differences from historical local derivatives

`build_gold1200.py` and `build_gold1200_v2.py` accepted only a subset of tags,
dropped short labels and used first-occurrence lookup even where the v2
comment/docstring advertised a positional conversion. v3 then applied the local
C1 containing-clause policy. Neither transformation is identical to original
human boundaries. C1U/P1 repair in the approved parent establishes mechanical
consistency, not new independent human semantic verification.

CI47502932121 applies the opaque historical-held/VAL exclusion first. Of the
267 Russian rows, 248 are protected document overlaps and their annotations
are not parsed for this work. Of the 19 remaining rows, 14 have untagged-text
disagreement and one an unclosed tag; they remain quarantined without content
editing. Four rows / twelve human spans pass strict QC. Two of them are outside
all gold1200 versions; both have confirmed v19 training exposure (one document,
one donor fragment). Thus **zero independent probe pairs** can be claimed.

The frozen diagnostic measures the unchanged ensemble against those two
outside-gold human references. A separate two-input historical TRAIN diagnostic
compares original human labels with our approved C1 gold on **exactly the same
inputs**. It is not human–human A/B agreement, nor evidence that new gold should
be rewritten to improve model F1. The 4-pair human-ready file is a high-priority
future augmentation queue, not silently added to the isolated silver arm or
approved for the final campaign before A/B and source-rights resolution.
