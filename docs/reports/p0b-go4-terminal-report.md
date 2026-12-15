# P0B-GO-4 — terminal Actions evidence for Push2

Source/PR head: `8156061eb1edcc6ed3b7b94e24d2804a5d45a5f0`; sole parent `d7726c0c3b3ffc5f9396a11c7f06108e5467c199`; PR [50](https://github.com/Igorr112323/Smarty_Chumkov/pull/50), draft/open at read time. Push2 used the second of the three permitted pushes. This report retains the old outcome; it does **not** turn a failed run into PASS.

## Terminal outcomes

All ten automatic runs are terminal, `pull_request`, attempt1, at the exact source above. These are authenticated read-only API results, not newly dispatched/rerun workflows. [Machine-readable summary](p0b-go4-actions-evidence/terminal-summary.json), [indexed sanitized evidence](p0b-go4-actions-evidence/bundle-index.json).

| Run | Workflow | Conclusion | Relevant boundary |
|---|---|---|---|
| [49411037555](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037555) | ci | FAILURE | Exactly two failed jobs: Python3.10 clean/full; twelve executing jobs SUCCESS, public-evidence SKIPPED |
| [49411037700](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037700) | metrics | FAILURE | data-quality SUCCESS; development FAILURE; held SKIPPED |
| [49411037710](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037710) | benchmarks | FAILURE | model-speed FAILURE; lexical SUCCESS |
| [49411037501](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037501) | windows-exe | SUCCESS | Authored/package lane; gated publication job SKIPPED |
| [49411037699](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037699) | clean-encoder-training | SUCCESS | No scientific-fit/publication permission inferred |
| [49411037449](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037449) | semantic | SUCCESS | Ordinary authored checks only |
| [49411037667](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037667) | dashboard | SUCCESS | Gated publication SKIPPED |
| [49411037509](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037509) | verified-release | SUCCESS | Both gated release/publication jobs SKIPPED; no release |
| [49411037543](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037543) | package | SUCCESS | Package fixtures, not a publication |
| [49411037837](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49411037837) | clean-training | SUCCESS | Only ordinary fixture job executes; 26 scientific/research jobs SKIPPED |

### CI detail and honest count qualification

[Job/step metadata](p0b-go4-actions-evidence/49411037555-jobs.json), [qualification levels](p0b-go4-actions-evidence/ci-qualification.json). Python3.10 counts below are directly read from complete genuine ACTUAL records and traceback logs obtained under GO5. For successful old jobs, counts are the **enforced actual-JUnit qualification** of the successful step at8156061; their raw XML was not freshly downloaded or locally parsed. No raw old XML is fabricated or relabelled as inspected.

| Scope | Job | Count qualification | F/E/S | Result |
|---|---:|---:|---:|---|
| Python3.10 clean | 152086415149 | 1854 collected / 1850 passed | 4/0/0 | FAIL, genuine ACTUAL |
| Python3.10 full | 152086415297 | 2311 collected / 2307 passed | 4/0/0 | FAIL, genuine ACTUAL |
| Python3.11 clean | 152086415501 | enforced1854 | enforced0/0/0 | successful JUnit validator |
| Python3.11 full | 152086415192 | enforced2311 | enforced0/0/0 | successful JUnit validator |
| current training, five whole files | 152087399278 | enforced167 | enforced0/0/0 | successful JUnit validator |
| current wave2, fourteen whole files | 152086414980 | enforced243 | enforced0/0/0 | successful JUnit validator |
| current Modern, four whole files | 152086414948 | enforced39 | enforced0/0/0 | successful JUnit validator |
| historical integrity@1683 | 152086415175 | enforced53 | enforced0/0/0 | successful JUnit validator |
| historical training@291680 | 152086415205 | enforced180 | enforced0/0/0 | successful JUnit validator |
| historical V6 core@e49 | 152086415278 | enforced27 | enforced0/0/0 | successful JUnit validator |
| historical sealed V7@d772 | 152086415226 | enforced381 | enforced0/0/0 | successful JUnit validator |
| historical wave2@1587 | 152086415186 | enforced242 | enforced0/0/0 | successful JUnit validator |

Ownership-policy152086081289 and real-browser annotation152086080991 succeeded. V6 numerical74 remains a separate **historical sealed qualification**, not74 new PR pytest passes and not101 new passes when combined with core27. Source/trigger identities remain distinct.

## Two genuine Python3.10 failures, read under GO5

Both complete job logs were read through authenticated Location-only/no-follow API302 followed by direct external fetch. No public-evidence dispatch was used. Signed URLs/tokens were not saved. Bounded excerpts retain exact source timestamps; these are external log timestamps, not a declaration of the local date.

- clean: [all tracebacks/summary](p0b-go5-evidence/pre-fix-py310-clean-excerpts.txt), [complete ACTUAL text](p0b-go5-evidence/pre-fix-py310-clean-actual.txt), [parsed complete ACTUAL](p0b-go5-evidence/pre-fix-py310-clean-actual.json).
- full: [all tracebacks/summary](p0b-go5-evidence/pre-fix-py310-full-excerpts.txt), [complete ACTUAL text](p0b-go5-evidence/pre-fix-py310-full-actual.txt), [parsed complete ACTUAL](p0b-go5-evidence/pre-fix-py310-full-actual.json).

Both are Python3.10.22 on Ubuntu22.04.5LTS, runner2.338.2, ubuntu-22.04 image20261207.385.1. Clean125/full159 whole files; collection errors0, deselected0, errors0, skipped0; `pytest_exit_code=1`, `junit_present=true`, `all_pass=false`. Both have the same four nodes in `tests/test_v7_span_mechanism_diagnostic.py`; every traceback reaches `source_facts:106`, the calibration-assignment substring assertion. Full has no independent full-only failed/error node; its weight assembly succeeded before pytest. See [GO5 first-cause qualification](p0b-go5-evidence/pre-fix-evidence-qualification.json) and [minimal compatibility report](p0b-go5-report.md).

Artifact metadata/logs corroborate clean16817112916 (`6d6bcea1146bf1a757c03665872b97dbed06f2915b6b03a0b00d101873cc18da`) and full16819415264 (`9a6459a6edad660064ba5f8d227d4ce78d6e4977b673d6ca1364de8f380b0a69`). Those are **artifact ZIP digests**, not source Git SHAs or locally verified ZIP/log hashes; ZIP/raw JUnit were not downloaded.

## Debts, counters and STOP boundary

- Metrics development job152086478925 failed step13 `Val development gate (not a held acceptance)`; held152086083532 is SKIPPED. One authorized automatic Push2 development invocation is recorded **separately** from manual/research VAL=0. Actual automatic row/inference/update counts are not invented.
- Benchmarks model-speed152086079974 failed step6 `Actual model product; missing head is an immediate delivery defect, never a timing`. Its detailed first cause/timing was not inspected or repaired here. A failed speed job is not a qualified new timing. Lexical152086080380 succeeded.
- `quality-open` and `speed-open` remain. Historical reusedVAL150 SpanF1=.4406779661 at tokenFPR=.2850507983 and speed=.0608849900s>.025s remain historical debt context, lineage=null; no new quality/speed claim follows from authored CI.
- Research fits/refits/searches/replays, manual/research VAL, held/test301, protected evaluation, dispatch/rerun, merge/release/tag/publication and watcher/successor creation: **0**. Authored fixture optimizer updates/forwards and routine automatic development operations are distinct, uncounted here (`null`), not falsely0.
- The original GO4 outcome was full STOP. GO5 supplies only conditional permission for one proven mechanical compatibility fix and final Push3; no scientific continuation, threshold/gate repair or fourth/report-only push is authorized.

Original [GO4 pre-push report](p0b-go4-report.md), ownership204/202 transitions, plans61/maps83, twelve sole-new-pin proofs, historical receipts and the initial compiler237P5F evidence remain unchanged.
