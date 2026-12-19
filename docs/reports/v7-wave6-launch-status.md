# V7 — actual common wave6: launch and nonterminal status

**One real dispatch only:** [run 49164061914, attempt 1](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49164061914), source `fdfb8be243fb1738dede048ec18cbd82219c9558`; registration `v7-next-common-three-branch-001`, plan SHA256 `f3237173fbad5101899d38d7061eb3796a98300eedd3209f496a083b827f44be`.

This is **not** a completed wave6 or a new FULL5 quality verdict. The API currently labels the parent run `queued`, while parallel jobs are active; neither label is a scientific completion count. The original running snapshot and all 202 execution pins remain unchanged. No useful parallel work was cancelled, no redispatch/recovery was performed, and no finished component was replayed.

## Observed actual execution

- **Admission succeeded:** authored tests and native-artifact verification of the actual wave5 FULL5 closure/table/verdict passed. Original artifact serialization and authenticated decoded aggregate were compared structurally, not repinned as identical bytes.
- **Self-training source admission succeeded:** both exact original payloads authenticated before parsing, including the original ruSciBench LFS target. Source rows: SberQuAD 1,626 + ruSciBench 1,374 = **3,000**. Original-gold/protected isolation excluded 395, leaving **2,605 unlabeled rows**, above the unchanged minimum 2,048. Empty spans were not treated as negative labels; protected text/labels and VAL/held were not opened. This is pool admission, **not** successful pseudo-label selection or a trained student.
- All ten missing-combination jobs report success. Their DAG status alone is **not** promoted to raw-verified FULL5 fit counts or quality; the collector must still validate matrices/emissions/predictions and lineage. Completed components must be adopted in any later continuation, without encoder/lexical/IDF refits.
- **Legal source job 151239892002 failed** with an authenticated `ValueError` stage receipt. The exact approved checksum metadata uses BSD `MD5(filename)= hash`, whereas the executed parser accepts GNU `hash  filename`. The mismatch is deterministically reproduced on the authenticated approved metadata bytes, before any local archive/XML request. The native runtime traceback could not be retrieved locally, so its exact failing line is not claimed independently verified.
- **Self-label shard 6 / job 151240427971 failed**, also with an authenticated `ValueError` stage receipt. Its exact root cause is not yet verified; no confidence/quota reduction or substitute source has been introduced. Other teacher/diagnostic jobs are still active at this observation.

Machine-readable observation and exact native artifact identities: `data/v7_wave6_common_execution_receipt.json`. Authenticated source and failure frames: `docs/reports/v7-evidence/learning-wave6-launch/`.

## Inert, not-yet-activated metadata repair

`tools/v7_wave6_legal_metadata.py` is a **new inert successor adapter**, not imported by the running workflow, and does not modify the historical transport/parser or registration. It first authenticates the original URL/checksum metadata bytes, explicitly parses BSD/GNU checksum syntax, and supplies fields to the unchanged five-lite-volume contract in memory. It does not rewrite original source metadata, relax any checksum, select full-corpus URLs, substitute a source, supply execution authority, or initiate network/corpus/model IO.

Validation: **10 adapter tests passed; combined 12-module authored suite 340 passed, two existing scheduler warnings.** The adapter also accepted the exact approved metadata and returned only the original five lite volumes. No local corpus/archive/XML request, scientific fit or model inference was performed. The earlier broader frozen regression remains documented separately as 442 passed / one existing unchanged expectation mismatch; it was not edited or waived.

Any activation must be separately registered as missing-only mechanical continuation of this same common wave, adopting all actual completed components. This file is not such a launch and does not silently change run 49164061914.

The three authorized scientific branches remain legal / pseudo-label self-training / annotation-consistency diagnostics. Automated diagnostics are not human-human agreement or a proven quality ceiling; human review has not happened. **VAL still requires an eligible complete FULL5 winner >0.372 at actual tokenFPR≤0.40 and a new user command; held remains closed.** No refreshed ETA is promised before real remaining feasibility/throughput is known.
