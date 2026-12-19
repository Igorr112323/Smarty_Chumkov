# V6 supplement A–F — preregistered research, not a final campaign refit

The user's supplement explicitly authorizes inventory, coordinate QC, isolation,
a frozen mFAVA probe, and isolated silver experiments while external A/B gold
review inputs are pending. The original V6 campaign and its final retrain remain
gated on those inputs. Neither a workflow success nor this supplement completes
human review, approves new product gold, or promotes a runtime.

## First stage: census before annotation import or experiments

- Read every available `Dataset/` collection and the declared development-only
  derivatives in `data/auxiliary_sources_v6.json` in CI. Report schemas, counts,
  mapping coverage, original SHA and unavailable LFS targets; never count a
  pointer as a dataset. Do not infer annotation or license from a directory name.
- Do **not** open/hash `gold.jsonl`, any `gold1200*.jsonl` or held files. Their
  inventory cells cite existing public structural reports and frozen SHA; they
  are not fresh QC. Install a filename read-deny audit hook as defense in depth.
- Use the CI-approved `data/protected_fingerprints.json` for historical-held and
  validation exclusion, plus approved TRAIN and training-only mFAVA copies for
  exposure mapping. Raw auxiliary documents necessarily pass through a hash
  calculation, including duplicates of protected documents; do not claim that
  no auxiliary text matching held was read. Protected files and model evaluation
  on protected overlaps stay forbidden.
- Normalized duplicates mean the **existing** NFC + casefold + whitespace
  equality, also checking component documents and supplied IDs. This does not
  detect arbitrary semantic paraphrases; no broader near-duplicate claim.
- Census emits aggregate schemas and opaque ID/hash mappings only. It does not
  import annotation labels, train, admit data, run inference, or tune anything.
- A source with unmapped documents cannot be admitted. The required historical
  regressions are three v19 documents and 102 held-v1 pair IDs in old training;
  counts must be verified in CI, not hard-coded as successful outcomes.

## Coordinate and admission contract

All converted spans use inclusive first/last Unicode character indices. One
strict `tools/span_coordinates.py` converts explicit end-exclusive sources;
empty/inverted/out-of-bounds ranges and mismatched supplied text fail. No
clipping or `str.find` relocation. Missing independent `span.text` is counted as
missing, not as proof of equality. Duplicate IDs/inputs/spans require explicit
quarantine before admission. Product matching/IoU/tokenization do not change.

A later QC manifest and successful CI receipt must pin the exact admitted
research-only auxiliary files; merely passing a path to a trainer is not
approval. The unchanged parent registry is still loaded by
`tools/training_registry.py`. New auxiliary admission may not bypass its
SHA/role/symlink checks or authorize final product training.

## Frozen probe and experiment specification (before any measurements)

1. Audit all Russian mFAVA source IDs, old `train_extra`, v2/v3 and generated
   donor/previous experiment exposure. `outside gold1200` is not a claim of
   independence. Prefer an all-known-exposure-disjoint cohort; if none remains,
   report zero independent examples and an explicitly exposure-qualified
   diagnostic. No VAL/held overlapping example may be probed or trained.
2. Evaluate the **unchanged checked-in ensemble** against recoverable original
   human tag boundaries, using unchanged protocol 1.0.0, inclusive IoU≥0.5,
   prediction-order greedy matching, and `\S+` token universe. Report raw
   span/token/pair matrices. Model–human and model–our-C1-gold agreement are
   separate cells on exactly the same eligible inputs, not human–human A/B.
   Freeze membership/SHAs before inference. Do not use probe results to select
   source fractions or change the parser/guide.
3. One isolated RAGTruth-RU **machine-translated weak TRAIN** head experiment:
   deterministic SHA-ranked, at most 600 QC/isolation-passed positive and 150
   negative pairs, same encoder and five per-token channels, unchanged candidate
   extractor and decoder. Use current head estimator parameters; no new model,
   feature, threshold or alpha search. Compare a fresh same-data control to
   identical training plus silver at fixed weight 0.20. Measure VAL at the exact
   checked-in alpha/policy and also show the unchanged lexical alpha=0 reference.
   Run an independent exact-weight refit of both forests in separate processes.
   This is a fixed operating-point contribution, not a final optimized model or
   proof that other fractions cannot work. Do not replace any runtime file.
4. If a source does not pass explicit QC/isolation/rights policy, do not silently
   substitute another source, relabel RuFacts units as boundaries, or fabricate
   a silver delta. Record the blocker and any preregistration amendment before
   the first affected measurement. RuFacts can only supply candidate/pair weak
   labels, never target fragment-boundary gold. English RAGTruth remains a
   separately identified initialization/pretraining option, not human RU gold.
5. Translation audit reuses the completed historical Actions run and bundle;
   no new translation or favorable rerun. Check planned keys vs actual keys,
   original/aligned files, all six shard job receipts and a deterministic sample
   for mechanical/script flags. Human semantic translation quality is unknown
   without real human review. Regression-test no loss when merging empty,
   partial, malformed or conflicting shards; writes must be atomic/fail closed.

Later source-fraction experiments must be separate preregistered CI cells.
After A/B review the priority is reviewed gold > mFAVA human > silver > synthetic.
No final retrain, original Part2–6 progression, blind control, held access,
default change, main merge, or repetition of the completed V5 control occurs
under this supplement.
