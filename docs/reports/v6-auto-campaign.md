# V6: automatic QC → AI silver → nested ensemble → one final VAL

> **Действующее решение:** транспорт TRAIN/QC отменён, обычные файлы и CI artifacts
> разрешены. Нижние описания storage-only и приватного ресурса — история, не gate.
> [Exact TRAIN-only replay](v6-qc-plaintext.md) **47636261727 SUCCESS, 4/4 full SHA/bytes**;
> actual no-fit **47637490851 SUCCESS, all18 populations, all6000/1300 independent oracle**.
> QC47638961113 **SUCCESS,18fresh+18exact**, isolated1300 ΔF1=0 [0;0]; [results](v6-qc-evidence/ordinary-completed-selection-results.md).
> Теперь silver250 → nested stacking → final freeze → single final VAL → таблицы, без новых согласований.
> Полный исходный plaintext SHA/bytes обязателен; mismatch означает STOP/report.
> [Scope-инцидент автоматического legacy PR CI](../../data/v6_automatic_legacy_PR_scope_incident.json)
> сохранён отдельно: старый TRAIN/VAL check отменён, его outputs не используются для
> выбора. Нулевой доступ к VAL за этот интервал не заявляется.

## Актуальное продолжение после QC

QC OOF закрыт: [receipt](../../data/v6_qc_ablation_receipt.json), все4points/six TRAIN contrasts/four separate reference-only effects опубликованы. Retained winner F1.368182 [.306604;.429908] / tokenFPR.397024 [.335399;.457462] на QC gold. Изолированный1300 training effect0 [0;0]; same-prediction nine-endpoint reference effect−.004545 [−.014286;0]. Это валидный нулевой результат, не технический FAIL. Silver250 A/B/seal/arbitration и отдельный OOF silver(.2) теперь в работе; final labels пока0. Held закрыт, single final VAL ещё не потрачен.

## Исторический ход кампании (нижние storage gates отменены)

## Краткий статус до ordinary continuation

**Закрыты registered SELECT (через отдельно разрешённое technical completion)
и proof-only QC, не вся кампания.** Completion47558515498 **SUCCESS**:19arms,
6missing bundles+6exact refits,108retained bundles без refit; winner ниже.
Proof-only QC47551713243 **SUCCESS** после83zero-skip fixtures, без model quality
scoring. **Следующая стадия — только изолированная QC OOF ablation**.

- Подтверждены прежние67+1 raw text/offset mismatch;9доказуемых endpoint-правок
  дали9изменённых TRAIN-пар. Остальные58+1mismatch и32записи overlap/type conflict
  оставлены без голосования моделей и без объявления C1U равенства proof семантики.
- Аудированы все6000controlled-world pairs;1300пар получили границы только ложной
  первойentity-клаузы. Среди ранее выбранных800таких200; membership не менялся.
- Encrypted prediction-free250 доставлены только в приватную рабочую папку.
  **Проход A (document-first) начат как private unsealed draft.** B, сравнение,
  арбитраж и complete250seal ещё не выполнены; финально принятых AI labels0,
  human labels0. Draft-строки не идут в TRAIN и не выдаются за готовые250.
- OOF/VAL effect QC, silver increment и nested stacking point+CI **не измерены**.
  Исходный SELECT47545219874 завершился **FAIL**, не «нет допустимых точек»:
  сохранены18/19 outer OOF points/raw matrices, но отсутствуют union-arm и общий
  bootstrap. [Точный error/partial report и статус](v6-contract40-evidence/failed-select-status.md).
  Исходный SELECT не повторяется. Read-only CI audit47556127857 **SUCCESS**:
  сохранены108fresh+108exact completed bundles; union-head123features vs legacy78.
  Куратор отдельно разрешил technical completion только6missing union bundles
  и общий bootstrap, после no-refit re-export parity одного готового bundle.
  Authored CI47558381600 **SUCCESS**,57zero-skip tests. Technical completion
  **47558515498@e80373c SUCCESS**: no-fit retained-bundle parity4269rows/max|Δ|=0,
  6missing bundles+6exact refits,108retained без refit; all19points/CIs закрыты.
  Winner `lexical_fuzzy_entities`: **F1 .372727 [.309795;.434968]**,
  tokenFPR **.398785 [.336511;.458989]**. ΔF1+.020304
  [−.029354;+.070061], Holm30p=1; это point-winner, не подтверждённый прирост
  или цель.50. [Все19arms/raw matrices](v6-contract40-evidence/completed-selection-results.md).
  **Только QC-ablation следующая**; AI A/B/stacking пока не продолжаются.
  Промежуточный CONFIRM не запускать; финальная VAL только после общего freeze.
- Held закрыт, speed red/frozen, PR50 draft. Историческая coverage42/18/24
  остаётся неполной; ни успех целиF1≥.50, ни исчерпание ресурсов не заявлены.

## Current state — not a results claim

The curator has explicitly removed external human A/B annotation from the
critical path. The original manual infrastructure remains groundwork. Genuine
new human labels: **0**. Final sealed/arbitrated AI-assisted labels: **0**;
document-first A work has started privately but remains an unsealed draft.
No new-stage silver fit,
ensemble fit, QC quality effect, final freeze, final VAL or held evaluation has
been completed by this extension.

**Current private-resource availability:** after target-aware authored CI
47625684995 PASS235zero-skip tests, the pre-dispatch check found no original
`.private/v6-auto/` directory/key/blind input/unsealed drafts in this workspace.
Historical private-transfer/A-draft statements below describe prior activity,
not currently available private files; final sealed/admitted AI labels remain0.
[Resource incident](../../data/v6_qc_target_completion_transport_blocker.json).
The key was not regenerated and no source packet was substituted/reconstructed.
The curator then authorized **feasibility/design only**, not recovery.
[Read-only audit47631491433 SUCCESS62zero-skip tests](v6-qc-transport-feasibility.md)
reverified exact retained artifact metadata without source downloads; both
session/CI Secrets-metadata probes return403, environments count0. Protected
original-key backup existence, durable escrow/cold-restore proof and exact
TRAIN-only reproduction remain unestablished. Closed prepare consumes VAL;
the frozen new-raw-evidence sealer also needs the original key, so input-only
rekey is insufficient. [Storage-first protocol proposal](../protocol/v6-qc-transport-recovery-proposal.md)
is not execution authority. Initial audit authored FAIL47631032568/59tests/1failure
and saved-JUnit-only diagnosis47631239538 are preserved, not erased by the
separate62PASS audit. No key generation/retrieval, secret write, reconstruction,
QCprepare repeat or new target preflight/OOF/model fit occurred. Silver
annotation cannot resume merely to work around this stage2 resource blocker.
The subsequent **`approve_storage_only_protocol`** choice is recorded in
[storage-only status](v6-qc-transport-storage.md): backend setup/authored cold-
restore only, after protected access. No actual backend is named/connected;
Secrets403 and unavailable GitHub connector do not prevent repo/CI access but
prevent assuming storage provisioning capability. No key/canary/config writes
or storage PASS; TRAIN recovery/preflight/models remain unauthorized by that choice.

The new `v6_auto_label_qc_plan.json` registers only proof-rule fixtures followed
by one CI-only QC/blind-input encryption stage. Rule definitions and privacy/
lineage/final-confirmation requirements:
[`v6-auto-final-campaign.md`](../protocol/v6-auto-final-campaign.md).
AI-specific provenance and two-strategy annotation instructions:
[`ai-silver-v6.md`](../annotation/ai-silver-v6.md).

The controlled-world `entity` generator's original full target includes an
unchanged supported second conjunct. R4b isolates the complete false first
conjunct **only in that formally reconstructed template**. The CI counts are now
archived below. This does not establish a detector F1 uplift or certify the
unresolved natural labels.

| Deliverable | Evidence status |
|---|---|
| Rule / before-after-reason ledger / positive+refusal regressions | CI47551548343 SUCCESS:83tests/0failure/0error/0skip; corpus not opened |
| Full generator consistency audit and residual mismatch remeasurement | CI47551713243 SUCCESS; proof-only counts below; no model-quality effects measured |
| Exact locked250 prediction-free input transfer | Encrypted export SUCCESS; opened only under ignored private workspace, no labels/predictions/lineage in input |
| AI-assisted A/B strategy passes and arbitration | A private draft started; no complete A/B seal or arbitration, final0/250; not human |
| Mandatory isolated1300synthetic-fix QC OOF ablation | [Registered](v6-qc-ablation.md); both previous FAILs preserved. Target-aware authored CI47625684995 PASS235. Separate read-only transport feasibility CI47631491433 PASS62, **not recovery readiness**: Secrets metadata403, escrow/backup/exact TRAIN-only reproduction unproved. [Storage-first proposal](../protocol/v6-qc-transport-recovery-proposal.md) needs separate execution authority. No new preflight/rekey/reconstruction/OOF |
| Separate downweighted silver TRAIN arm, OOF increment+CI | Not registered/run |
| Honest nested bagging/logistic/GBM stacking points+CI | Not registered/run |
| All historical candidate/cut-layer rebaseline | Incomplete:42 rows,18 mappings,24 unmeasured |
| Final frozen winner and single VAL point+CI | Not run; do not dispatch preliminary CONFIRM |
| Held / product promotion | Not authorized; unopened/unpromoted |

## Existing preliminary calculation is not repeated

Contract40 SELECT **47545219874**, attempt1, source
`64e0530ee77b4c2e22593f2a497cadd83b3dff64`, is **completed/failure** (job145752264792,
terminal18:39:39Z in the source GitHub record). It remains the only dispatch of
that TRAIN-only study. [Terminal failed receipt](../../data/v6_contract40_selection_receipt.json)
and [exact public reports/partial table](v6-contract40-evidence/failed-select-status.md)
retain18 completed OOF arms and `ValueError: exact forest feature index out of bounds`.
In that original run the missing `common_union_features` arm and bootstrap were
not completed; that partial artifact alone has no valid complete-table winner. Failure must **not** be interpreted as no
feasible points or as resource exhaustion. The separate read-only CI artifact audit47556127857 is now **SUCCESS**:
[receipt](../../data/v6_contract40_failure_audit_receipt.json),108completed fresh
and108exact independent refit bundles retained. The missing union head's123wide
matrix conflicts with the legacy export header78; no serialized model is retained
for that incomplete bundle. Six missing union bundles therefore require a separate
completion-only numerical CI run, not just offline header repair. Because the
curator explicitly said no new SELECT dispatch, narrow authorization was requested
and **explicitly granted**, with retained-bundle no-fit re-export semantic parity
required before the first new fit. [Prospective technical-completion protocol](../protocol/v6-contract40-technical-completion.md)
registers only that prerequisite, six missing bundles and original all19bootstrap,
not a new experiment or a full-study repeat. Same-plan authored CI47558381600
passed57tests/0failure/0skip and was sealed before the **single authorized
completion47558515498**, attempt1@e80373c, job145794170119: **SUCCESS**.
Actual retained-bundle no-fit parity passed on4269rows, max|Δ|=0 and identical
modelSHA. Six missing bundles and six independent exact refits completed;108
finished bundles were not fitted again, original artifact manifest unchanged.
The formerly missing union arm is now F1 .361386 [.297870;.424390], tokenFPR
.361673 [.299462;.422696]. All19points/CIs and raw matrices are available in
[results](v6-contract40-evidence/completed-selection-results.md),
[terminal receipt](../../data/v6_contract40_completion_receipt.json).
Current point-winner is `lexical_fuzzy_entities`, not a statistically confirmed
increment or product promotion. Stage1 valid OOF closure is complete; **QC
OOF ablation only is next**, before silver or stacking. No full-TRAIN/VAL/held
was performed. Original FAIL remains permanent and separately reported.
Do not rerun the original SELECT or this completion, or dispatch its CONFIRM.

The curator's latest **strict order** is SELECT closure → isolated QC OOF ablation
(in particular1300synthetic fixes) → guide-v1 AI250 → nested ensembles → single
final retrain/freeze/VAL → mandatory curator report. No annotation or later
numerical lever proceeds in parallel with unresolved SELECT. Only genuinely
established no-admissible points permits the requested direct-to-final route;
a technical failure does not. No new-campaign intermediate VAL is spent.

The historical negative/closed results and speed failures remain in
[`negative-results.md`](negative-results.md) and the existing evidence dossiers.
The browser harness incident remains diagnosed but **not repaired** by this
extension; new proof tests neither change the sealed UI/CSP nor substitute for
the original failed Chromium evidence. Research mechanics do not establish
contractual F1≥.50, speed PASS or exhausted resources.

## Sealed authored prerequisite

[CI47551548343](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47551548343),
source `6429f0e90d9c03b9c6cd1e988a652940f9cf0b7e`: **83 authored tests, 0 failure,
0 error, 0 skip**, prepare job skipped. [Receipt](../../data/v6_auto_label_qc_fixtures_receipt.json),
[exact aggregate](v6-auto-evidence/fixtures.json). This closes the proof/AEAD/source-gate
prerequisite only. Corpus was still unopened at that prerequisite; subsequent
terminal QC is below. Completed annotations and numerical model quality remain pending.

## Terminal QC evidence — candidate sidecars, not quality PASS

[CI47551713243](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47551713243),
attempt1, job145772685902, source `22f7669c999650bebeae41f519984a53a15a87a2`:
**SUCCESS**. [Receipt](../../data/v6_auto_label_qc_receipt.json),
[exact public aggregate](v6-auto-evidence/qc.json). Artifact15945932359,
GitHub digest `sha256:f2cf7bd0b5df30a5974b2acd8fce45a69bd5dd787906267511ee24e1ab1f8019`.
No retry, fits, predictions, threshold search, bootstrap, VAL quality or held read.

| Scope / correction | CI observation |
|---|---|
| Active raw gold after prior one-character fixes | 699rows/289spans;67 unmatched supplied strings before this new QC |
| New R1 anchored exact supplied-text endpoints | **9 events**, normalized changed pairs: **9 TRAIN**, no reported VAL label change |
| Raw gold residual after new QC | **58** unmatched; kept unchanged, not made "valid" by C1U slice equality |
| Active raw mFAVA | 2rows/5spans; **1** unmatched before and after;146inactive/protected rows not relabelled |
| Unresolved source queue | **59** text/offset records and **32 overlap/type-conflict records** retained; records are not unique erroneous-pair counts |
| Authored fact worlds | **6000** pairs audited; **1300** corrected pairs,6500spans; closed-template provenance, not human gold |
| Frozen filtered800 membership | **800** same inputs/order,600spans; **200** pairs have corrected first-conjunct labels |
| Active donor-clause generation | **395** pairs/spans; exact replay and supplied-clause geometry pass;0new semantic corrections; missing words do not prove falsity |
| Microclaims400/1400 | **2001/6973** generated pairs audited;1601/5573spans; declared-rule geometry passes, no semantic certification; actual current-head use0 |
| Candidate gold / VAL | **551/150** pairs,213/49spans; existing source files and approved references are not overwritten |

Only R1 produced new raw-source correction events in this run. R2/R3 remain
registered, refusal-tested rules, not invented nonzero results. The full private
before/after/reason ledger is encrypted in the artifact, SHA
`e35c7379827cc1cc491fb7efc4e3ae7560261253e59f5114e5d9a81dee929ea9`.
No row IDs, source snippets, old weak labels or annotations are published here.

The exact250 blind tasks were exported as authenticated-encryption ciphertext,
cohort `704ba536e67a170b5154afcb659d9b5cf692ff72ad0199b450148ffea839425e`,
then opened in ignored `.private/v6-auto/` for the authorized assistant. No full
corpus/annotation ZIP or private QC ledger was downloaded/decrypted locally.
Completed AI labels remain **0** until actual two-pass work and seals exist.
QC success is not TRAIN admission; OOF/VAL effects, silver and ensemble results
remain **not measured**. No additional VAL confirmation or held access occurred.

## VAL exposure distinction — no claim that legacy CI never reads VAL

The existing automatic PR workflow `.github/workflows/metrics.yml` independently
rebuilds/refits the unchanged canonical runtime and rechecks its old VAL threshold/
precision/type/confidence configurations (`--verify-config`/`--verify-bundled`).
For example, ordinary metrics47552079982@f7547f5 was observed in progress; its
numerical outputs were not used to select or tune this campaign. These legacy
reproducibility jobs are **not** a QC/silver/ensemble candidate confirmation and
are not counted as fresh independent validation. They also mean one must not
claim that no CI job has read VAL during development. The new QC job itself did
no VAL inference/quality evaluation; no new-campaign winner has been confirmed.

The final single **new-campaign** confirmation is still reserved until freeze,
but it will use an already repeatedly exposed/reused VAL, not an untouched test.
Conditional CIs and frozen thresholds do not erase that historical exposure or
selection optimism. Held remains a separate later-curator-command gate.
