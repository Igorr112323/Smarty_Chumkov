# V6 · handback readiness: что произойдёт при настоящем A/B возврате

**Сейчас: genuine labels0, κ=null, curator decision отсутствует, TRAIN admission
не разрешён.** Authored fixtures — проверка кода, не реальные reviewers/согласие.
Cohort250, source locks, guide, prediction-free A/B packets и offline UI неизменны.

## Вход и запуск

Существующий `train.yml component=new-human-v6` с явно заданными
`review_mode=compare|propose` и small pinned transport record
`data/reviews/v6-new/transport.json`. Нужны **настоящие** same-repository artifact
run/id/name/digest и sealed bundle: их никто не угадывает и не подставляет
фиктивными IDs. Формат/доставка — [handoff](new-gold-v6-handoff.md).

`validate` — только формат/полнота одного прохода. `compare` и `propose` требуют
**оба** separately sealed complete human passes, разные real reviewer identities,
attestation no-predictions/no-other-pass, matching cohort/guide/pass bytes. Полнота,
Unicode inclusive offsets, span types/text, evidence, duplicates, uncertain cases
и malformed archive проверяются fail closed; pending/uncertain не clean gold.
Followup reference/allocation snapshot — точные SHA успешного pre-label CI,
не произвольные присланные «старые labels».

## Автоматические private outputs после A/B seal

1. `agreement.json`: Cohenκ + observed agreement и matrices по pair/token,
   exact typed spans и by-type diagnostics; separately sealed pass hashes.
   Degenerate κ=null, не вымышленная1. Это agreement, не label truth.
2. `arbitration-status.json`: требуемые disagreements, supplied/missing IDs,
   `awaiting_post_seal_arbitration` или ещё **не проверенные** complete decisions.
   Даже если `propose` fails из-за отсутствующего/невалидного арбитража, этот
   status и agreement/diff сохраняются в artifact через `if: always()`.
3. `reference-diff-A-B.json`: изменения **каждого прохода отдельно**, пока это
   `NOT_adjudicated`.125exact-input MTweak и125«нет эталона» остаются отдельными
   denominators. No-reference rows имеют`changed=null`, неfalse/clean.
   Снимок содержит0exact old-human-gold references; не считать gold551error rate.

`compare` останавливается здесь: **ни candidate TRAIN, ни retrain proposal**.
При получении обеих A/B файлов эти отчёты создаются одним импортом без ручного
расчёта. До получения настоящих файлов чисел agreement не будет.

## После полного post-seal arbitration (`propose`)

Проверяются разные arbiter/reviewer identities, human attestation, pinned A/B
before hashes, полный охват disagreements, before/after/reason. Agreed cases
нельзя незаметно отредактировать. Только после успешной проверки:

- `arbitration-status.json` → `validated_all_disagreements_resolved`;
- `before-after-reason.json`: полные A/B before, adjudicated after, reason и hashes;
- `observed-annotation-discrepancy.json`: **adjudicated** comparison только с
  сопоставимыми references, counts/fractions/WilsonCI и dependence caveat;
- `all_new_human_quarantined.jsonl`: все250, `TRAIN_admitted=false`;
- candidate TRAIN150/reserved100 JSONLs **только при отдельном pre-label curator
  allocation**; без неё обе candidate files пустые, а не default250TRAIN;
- `human-retrain-proposal.json`: высший приоритет **принятых новых human labels**,
  conflict/replacement ledger, необходимые approvals и honest evaluation plan.

Retrain proposal: whole-document outer OOF, inner TRAIN-only cuts,
max F1 subject to tokenFPR≤.40(.35tie preference), independent refits, point+CI/
pairedΔ/multiplicity, frozen once-only VAL, future held freeze BEFORE access.
Она не запускает trainer/model inference, не меняет TRAIN/VAL/held и не
авторизует продвижение. Отдельные curator allocation и **TRAIN admission**
по QC/arbitration/rights/isolation обязательны. Принадлежность reviewer identity
проверяется по supplied attestations, не криптографически доказывается скриптом.

## Проверяемые сценарии CI

Authored fixtures покрывают125weak/125none; κ=1/κ=0/degenerate null; missing/
invalid arbitration с сохранённой диагностикой; no-curator→all quarantine;
полный before/after/reason; высший human priority без admission/retraining;
доставку без path traversal/links и inherited corpus-open isolation. Ordinary
CI3.10/3.11 clean/full и real-Chrome annotation fixtures остаются обязательными.

Полный `new_human_v6.main` (не только helper) дополнительно покрыт
`tests/test_new_human_v6_entrypoint.py`: 6 invented сценариев. Ordinary
[CI47544639831@2194bec](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47544639831)
**SUCCESS** на 3.10/3.11 clean/full и real-Chrome UI;
[validation receipt](../../data/v6_human_entrypoint_validation_receipt.json).
Без арбитража `compare` возвращает диагностику, `propose` сохраняет её перед
отказом; с проверенным арбитражем и без curator allocation все строки остаются
`unassigned`/quarantined. Same-person, nonblind и incomplete handback отвергнуты.
Это не genuine A/B, не принятие labels и не TRAIN admission.

**Известное ограничение browser harness:** CI47545206803 имел 1/4 failure,
хотя все четыре Python jobs прошли. Read-only diagnosis47546249257 по original
JUnit локализовала Playwright string polling/CSP `unsafe-eval` при resume.
Следующий CI47545709085 зелёный без изменения UI/test, поэтому причина **не
считается исправленной**. [Incident/trace](../../data/v6_authored_browser_incident.json).
Нужен test-only переход на locator assertions, не ослабление sealed UI CSP.
Текущие pins и согласованные UI/guide/packets сохранены; numerical SELECT не
повторялся. Это не реальные handback labels и не TRAIN admission.

Private output labels/IDs/texts не публикуются в issue evidence. Числа в этом
документе описывают locked cohort coverage, не будущий outcome разметки.
[Отдельное fresh50–100eval предложение](new-gold-v6-fresh-eval-proposal.md)
не переименовывает exposed250в independent control.
