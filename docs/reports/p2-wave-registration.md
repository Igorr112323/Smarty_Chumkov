# P2 wave registration — C-only development

Wave ID: P2-ac. Sources: previously bound W7/W8 saved C-only seven-count grids; no VAL, held or 129-FN list. Emit decoder arms at each fold's frozen threshold and gate; count-cap arms only where represented by the same saved grid. Results are development comparisons, not outer-OOF results. Missing arms are N/A. Any failure is technical, not a measurement.

P2b candidate selection is not registered here and must occur after the P2a table and before any T access. FULL5 evaluation is a separate registration. No VAL evaluation is authorized.

The existing P1A3 scientific AST, exact workflow, plan, runner-parent and single-attempt bindings remain frozen. The P2 routing/output amendment is not an amendment of these guards. If those P1A3 bindings reject P2, the CI run must stop rather than bypass them.

Technical re-attempt: run 49721513014 failed at `base_commit_unavailable` before opening any source artifact (verified artifacts: 0). P2-only full-history checkout is a mechanical recovery; prior P1A3 dispatch checkout depth is unchanged. The remaining original registration checks are not bypassed.

Technical re-attempt 49721987635: `GUARD_FAILED/scientific_ast_changed`, zero verified artifacts, before saved-source reads. P2 registration retargeting is incomplete; no P2a table and no P2b candidate registration or T evaluation. This is not a scientific result.

Local guard rehearsal on commit 75103af (P2 dispatch mode, no artifact access):
`require_base_history PASS`; `scientific_guard PASS`; `validate_plan PASS`;
`source_guard FAIL: old_job_semantics_changed`. Full `--stage verify` therefore
FAILS. The exact workflow-equivalence check and the remaining P2 run-history,
runner-scope and authored-test bindings have not been retargeted. No dispatch
is authorized until the complete guard passes on the final dispatch commit;
its registered parent must also be refreshed after further commits.
