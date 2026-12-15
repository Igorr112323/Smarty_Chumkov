# P0B-GO-5 — proven Python3.10 compatibility first cause → minimal fix → validation

**Pre-push evidence report.** Required sole parent: `8156061eb1edcc6ed3b7b94e24d2804a5d45a5f0`. PR [50](https://github.com/Igorr112323/Smarty_Chumkov/pull/50), branch `arena/a09b0669-smarty-chumkov`. Two pushes have already been used; this qualified compatibility change is for the **third and final** push. New commit/Actions IDs cannot truthfully exist in this precommit document; post-push qualification is a separate deliverable, with **no fourth/report-only push**.

## 1. Genuine pre-fix evidence, obtained before changing code

[Qualification](p0b-go5-evidence/pre-fix-evidence-qualification.json); [old terminal Actions report](p0b-go4-terminal-report.md). Both entire job logs in run[49411037555](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037555) were read through authenticated read-only job-log API302 (Location only/no-follow), then direct external fetch. Clean chunks0–7/full0–10 complete. No user download, proxy/search upload, public-evidence dispatch or secret/signed-URL file was used.

| Actual job | Python/platform | Selected / collected | Passed / F / E / S | Collection errors / deselected | pytest exit / JUnit / all_pass |
|---|---|---|---|---|---|
| [152086415149 clean](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037555/job/152086415149) | 3.10.22 / Ubuntu22.04.5LTS x64 | 125 / 1854 | 1850 / 4 / 0 / 0 | 0 / 0 | 1 / true / false |
| [152086415297 full](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037555/job/152086415297) | 3.10.22 / Ubuntu22.04.5LTS x64 | 159 / 2311 | 2307 / 4 / 0 / 0 | 0 / 0 | 1 / true / false |

Runner2.338.2; imageubuntu-22.04/20261207.385.1. Clean53.59s/full72.37s. The complete unabridged ACTUAL records, including the complete125/159-file arrays and `validation_error`, are retained in [clean text](p0b-go5-evidence/pre-fix-py310-clean-actual.txt)/[JSON](p0b-go5-evidence/pre-fix-py310-clean-actual.json) and [full text](p0b-go5-evidence/pre-fix-py310-full-actual.txt)/[JSON](p0b-go5-evidence/pre-fix-py310-full-actual.json). They are genuine log transcriptions, not reconstructed JUnits. Both retain source/trigger8156061, real PR merge GITHUB_SHA59236e9f…, unmodified pull_request event, `working_tree_modified=false`, `quality_result=null`, no scientific receipt.

Every FAILED node in **each** job:

1. `tests/test_v7_span_mechanism_diagnostic.py::test_only_committed_public_aggregates_and_static_sources_are_read`
2. `tests/test_v7_span_mechanism_diagnostic.py::test_saved_aggregate_tampering_fails_before_a_decision`
3. `tests/test_v7_span_mechanism_diagnostic.py::test_missing_measurements_stay_null_and_anchors_are_not_pair_counts`
4. `tests/test_v7_span_mechanism_diagnostic.py::test_bounded_aggregate_is_reproducible_without_scoring`

Complete chronological traceback sections and pytest short summaries: [clean](p0b-go5-evidence/pre-fix-py310-clean-excerpts.txt), [full](p0b-go5-evidence/pre-fix-py310-full-excerpts.txt). First traceback in both:

```text
tests/test_v7_span_mechanism_diagnostic.py:55 → diagnostic.build()
tools/v7_span_mechanism_diagnostic.py:143 → source_facts(root)
tools/v7_span_mechanism_diagnostic.py:106 → hard-coded calibration assignment in ast.unparse(nested_graph)
AssertionError
```

The other three fail at that exact same assertion, before their distinct checks can complete. Neither log has an ERROR/INTERNALERROR node or an additional full-only failure. Full weight assembly succeeded (`official_match True`) before pytest. Both complete failure sets are accounted for; no independent product/scientific cause occurs in these two regression failure sets. Metrics/speed failures are separate unchanged debts, not covered up by this diagnosis.

Raw old artifact ZIP/XML was not downloaded; genuine full logs with tracebacks+complete ACTUAL are the authorized substitute. Artifact ZIP digests are not misrepresented as locally verified log/source digests.

## 2. Mechanical cause demonstrated, not guessed from exit1

The original production source **already contains the exact intended calibration assignment**; `spanver/v7_inputs.py` is unchanged, SHA256`4d866f43e8486b65fa76ea27ad58dd0441391f9c181d6b0e1e232780e714f71a`.

The diagnostic checks an `ast.unparse` string, not that original text. Official CPython[v3.10.22 Lib/ast.py](https://github.com/python/cpython/blob/v3.10.22/Lib/ast.py), retrieved by ordinary GitHub contents API, SHA256`2bacf018a141dd55b5ab20e4e2cc39ca7390b26f06948f8a8cb6edbedc292829`, renders:

```python
# 3.10.22 formatter:
calibration = {pid for (pid, f) in outer.items() if f == (fold + 1) % 5}
# 3.11 formatter:
calibration = {pid for pid, f in outer.items() if f == (fold + 1) % 5}
```

Both parse to identical complete assignment ASTs. Executing that exact stdlib formatter **under local Python3.11**, against original8156061 source-only blobs, reproduces the old failure at `source_facts:106`; current3.11 formatter passes the original static checks. [Pre-change reference proof](p0b-go5-evidence/pre-fix-ast-formatter-reference.json).

This is a **formatter/reference experiment, not a local Python3.10 interpreter run**. Local3.10 remains `NOT_RUN_LOCAL / delegated_to_PR_matrix`. Syntax parsing with `feature_version=(3,10)` is likewise not runtime PASS.

## 3. Minimal semantics-preserving test compatibility fix

Only two existing code files change:

- `tools/v7_span_mechanism_diagnostic.py`: replace **one** formatting-dependent substring assertion with equality of the **complete parsed assignment AST**, excluding only source-position attributes. The expected target, tuple names/order, iterator, equality, fold+1 and modulo5 all remain mandatory. Diagnostic assert count remains22→22; every other assertion is unchanged.
- `tests/test_v7_span_mechanism_diagnostic.py`: extend the existing public-read case; accept both stdlib formatter spellings and reject six authored semantic mutations (fold+2, modulo6, inequality, wrong iterator, swapped tuple targets, renamed assignment target). No new parametrization/case, no deleted assertion. Diagnostic suite remains14 cases.

This is static-source test compatibility only. No runtime/training/evaluator/scorer import or new corpus/saved-score analysis was added. No production/source data, scientific tool behavior, plan, receipt, workflow, requirement, pin, threshold or gate changed. No skip/xfail/deselection/count reduction/matrix removal/backport dependency was used.

[Static compatibility validation](p0b-go5-evidence/static-compatibility-validation.json): all remaining static checks pass with the exact3.10.22 formatter; the extended regression catches the original old checker. The public aggregate is **byte-identical** to the already committed golden output under both formatters:25344bytes, SHA256`e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144`. Golden measurements/decision are not edited. P1 stays **EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED**.

## 4. Repeated final-code local validation

All rows below have actual local JUnits, suite totals reconciled with testcase elements, F/E/S=0/0/0. [Machine table](p0b-go5-evidence/local-validation.json); [evidence digest index](p0b-go5-evidence/bundle-index.json). Overlapping scopes are **not additive**.

| Scope | Actual passes | Seconds | Evidence |
|---|---:|---:|---|
| Python3.11 clean,125 whole files | 1854 | 42.57 | [JUnit](p0b-go5-evidence/clean-py311.xml) |
| Python3.11 full,159 whole files | 2311 | 64.90 | [JUnit](p0b-go5-evidence/full-py311.xml) |
| current wave2,14 whole files | 243 | 40.22 | [JUnit](p0b-go5-evidence/wave2-current.xml) |
| historical wave2@1587,14 whole files | 242 | 22.66 | [JUnit](p0b-go5-evidence/wave2-historical.xml) |
| current training,5 whole functional files | 167 | 15.28 | [JUnit](p0b-go5-evidence/training-current.xml) |
| historical training@291680,all6 whole files | 180 | 14.60 | [JUnit](p0b-go5-evidence/training-historical.xml) |
| Modern,4 whole files | 39 | 14.36 | [JUnit](p0b-go5-evidence/modern-current.xml) |
| historical integrity@1683,2 whole files | 53 | 5.36 | [JUnit](p0b-go5-evidence/integrity-historical.xml) |
| historical sealed V7@d772,16 whole files | 381 | 49.80 | [JUnit](p0b-go5-evidence/sealed-v7-historical.xml) |
| V6 core@e49,whole file,not numeric | 27 | 0.77 | [JUnit](p0b-go5-evidence/v6-core-replay.xml) |
| governance,4 whole files | 216 | 10.77 | [JUnit](p0b-go5-evidence/governance-final.xml) |
| focused diagnostic,unchanged14 cases | 14 | 1.31 | [JUnit](p0b-go5-evidence/diagnostic-focused.xml) |
| local Python3.10 clean/full | NOT_RUN_LOCAL | — | delegated to genuine PR matrix, not replaced by static proof |

Clean is actually ML-free: no importable NumPy/Torch/Transformers/PyArrow, imported-ML list empty. Local numerical environments are separated: PyPI Torch2.2.2/Transformers4.44.2 production fixtures versus PyPI Torch2.6.0/Transformers4.53.3 Modern fixtures. These local CUDA wheels are **not** original hosted-runner+cpu wheel RECORDs; that identity remains null. Requirements files are unchanged.

Raw current local provenance remains `tested_source_sha=null`, base8156061, dirty=true, trigger/Actions URL=null. Historical source SHA is explicit and is **not** the trigger SHA. Selected test/harness/registry bytes match the final inputs; only public reports are subsequently added. Local JUnits are never rewritten to claim the later commit SHA.

Historical snapshots are bounded byte-exact source/public-metadata archives, no old-source overlay, with unconsumed raw inputs/weights/native artifacts omitted. [Archive qualification](p0b-go5-evidence/historical-source-qualification.json). Integrity uses local load_plan plus direct two-file pytest only, not controller context/guard/publisher/quantization. Training uses load_plan, existing install_io_guard and all6 pytest files in the **same process**, with all output inside its original m.OUT; current five-file167 uses the same guard. Clean-interpreter source preflights are retained; the numerical venv was already installed for current fixtures. Actual runner before-dependency load_plan ordering is unchanged.

## 5. Preserved ownership, pins and closure gates

[Noninterference/recovery proof](p0b-go5-evidence/noninterference-and-recovery.json):

- **204** whole-file owners, **202** original transition records unchanged; no orphan/unresolved/fake owner. The diagnostic remains its existing clean/full owner and14-case scope.
- **61** scientific plans /58 with maps / **83** maps byte-identical; neither compatibility path occurs in those maps. Existing46drift plans/144map-path occurrences/141unique plan-path pairs/55paths unchanged; no new pin or fourth drift.
- Exact [integrity2](p0b-go5-evidence/integrity-exact-drift.json), [training3](p0b-go5-evidence/training-exact-drift.json), [V6three](p0b-go5-evidence/v6-exact-drift.json) drift contracts pass without expansion.
- [V6 sealed guard](p0b-go5-evidence/v6-sealed-qualification.json) confirms111-file closure and historical74 at8fc/run47654571802, with zero new numerical executions/fits. Combined qualification is **27 new core replay +74 historical sealed**, never101 new PASS. Active retired workflow absent; exact archive retained.
- [Twelve-file supersession guard](p0b-go5-evidence/v7-test-supersession.json) passes. Twelve whole files contribute291 of the exact historical381 (other four90); current import closure differs only by the previously authorized wave2 test, where applicable. No scientific pin repin/overlay.
- [Wave2 node delta](p0b-go5-evidence/wave2-node-delta.json) remains exactly242→243/+1/removed0, sole refusal node `test_finish_existing_without_manual_ci_refuses_before_campaign_io`; original source/trigger distinction preserved.
- Metrics closure stays122 literal paths, unchanged reason/provenance/access/acceptance/target and manual/push-main/dispatch/workflow_call gates. No docs/tests/V7-research broad trigger or automatic held/schedule was added.
- Initial compiler237P5F evidence, GO4 recovery157exact/13ordinary+retired+3supplemental proofs, all historical publications and ownership ledgers remain unchanged.

The sandbox had resumed at oldb3b97 with missing/different published files. Before the fix, all19 differing files were preserved in ignored recovery storage,345 missing files restored, and1783 already-exact files verified. The same branch fast-forwarded to published8156061 without reset/switch/new branch/rename/force/push; clean state verified. A pre-existing extra retired workflow matched the exact archive and was preserved outside the active location. Backups/out/temp/venvs are **not** included in this change.

## 6. Final-push and STOP contract

The single shared mechanical first cause is proven by complete genuine failure sets plus exact formatter reproduction; the fix is limited to semantics-preserving test compatibility and passes all requested local lanes. Final review must still verify sole parent8156061, bounded diff/no deletion/no generated backup path, evidence digests and fast-forward remote8156061 before the one final push. No `--no-verify`, empty commit, force or recovery series.

After Push3, inspect all real3.10/3.11×clean/full cells and every specialized lane, using actual Actions/JUnit evidence, not local/static PASS substitutes. Any remaining failure or unqualified evidence produces full STOP; there is no fourth/report-only push, rerun/dispatch, watcher or scientific successor.

Research fits/refits/inference/searches/replays, manual/research VAL, held/test301, protected evaluation, dispatch/rerun, merge/release/tag/publication, watcher/successor: **0**. Authored fixture updates/forwards and the already authorized Push2 routine development invocation are separate (`null` counts where unmeasured), not blanket0. Push3 may trigger at most one authorized routine development invocation, only if actual literal production closure requires it; its actual status is pending here.

**quality-open / speed-open remain.** The original metrics development and model-speed failures are preserved in the GO4 terminal report; no thresholds, model delivery, science or acceptance debt is repaired by this compatibility change. SpanF1≥.50 at actual tokenFPR≤.40 and speed≤.025s remain immutable. P1 evidence-blocked is not an objective refutation and is not permission for saved-score diagnostics, new fits, WAVE9, held access or scientific continuation.
