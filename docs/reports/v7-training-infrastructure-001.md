# V7 training infrastructure001 · terminal180PASS, original FAIL preserved

**Task quality/speed acceptance отсутствует.** TRAIN/VAL/held payloads и pretrained
weights не открывались. Основной scope:
[protocol](../protocol/v7-training-infrastructure.md).

## Первый источник — сохранённый FAIL

- Source `2fe6f55d02764e0ed08f714917a3c3aff4668ed2`.
- Run [47691779734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47691779734),
  manual, attempt1, **FAILURE**.
- Actual JUnit **179tests:178PASS/1FAIL/0error/0skip**. Это не179PASS.
- Original36pin plan и неизменяемый initial plan SHA:
  `4b3beb08350001c5251a4e101c564e15b7466ef5ef2e8c591adec98845f2e061`.
- [Аутентифицированный aggregate](v7-evidence/training-infrastructure-001-initial-fixtures.json),
  SHA`50231f73f73689a31cfe7916f174942b5a467fb448536bb9d9ab02ce2e79443b`.
  [Terminal receipt](../../data/v7_training_infrastructure_initial_fixtures_receipt.json)
  содержит actual artifact16005311746, GitHub digest и bounded scope audit.

Единственный failure — `scheduler_partial` fault injection. Тест присваивал
`step` **экземпляру** scheduler; это добавляло callable в `__dict__` и
`SequentialLR.state_dict`. Строгий guard отвергал изменённую схему **до** optimizer,
а тест ошибочно ожидал изменившихся параметров. Семантика подтверждена actual
[pinned PyTorch2.6 source](https://github.com/pytorch/pytorch/blob/1eba9b3aa3c43f86f4a2c807ac8e12c4a7767340/torch/optim/lr_scheduler.py)
(`LRScheduler.state_dict`, `SequentialLR.state_dict`); code+LICENSE audit —
[provenance](../../data/v7_additional_research_provenance.json).

## Явная source-only fixture amendment001

Current36pin plan SHA:
`d3627d0cec9b7bb90db8fd1588c9b7b69379d74325ba4463e8617d07c857804d`.
Первый plan сохранён как `data/v7_training_infrastructure_initial_plan.json`;
current plan хранит `fixture_only_source_amendment_001` с old source/run/receipt,
old/new test SHA и причиной. **Единственный изменённый pinned файл** —
`tests/test_v7_fit_engine.py`:

- class-level fault injection без добавления instance state;
- проверка неизменённой state-dict schema и exact ожидаемого post-optimizer
  exception, плюс прежнее требование реального parameter change;
- отдельная regression-проверка: старое instance mutation действительно должно
  отвергаться до forward/optimizer.

Ни один исходный testcase не удалён/skip-нут, tolerance не ослаблен. Все input/
trainer/checkpoint/streaming implementations и controller byte-identical первому
источнику. Это исправление authored software test, **не** перезапуск task/pilot
для более удобного качества или quantization результата.

## Source-amended terminal CI —180PASS

- Source `291680ae315fb29f543cea355d400c7641f329bf`.
- Run [47692347451](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47692347451),
  manual, attempt1, **SUCCESS**. Actual **180PASS/0fail/error/skip**.
- Source-amended36pin plan SHA
  `d3627d0cec9b7bb90db8fd1588c9b7b69379d74325ba4463e8617d07c857804d`;
  исходный179-case FAIL выше не заменён и не скрыт.
- [Аутентифицированный aggregate](v7-evidence/training-infrastructure-001-fixtures.json),
  SHA`6e55aed0cb9822217c7c6ba20305f3ca12d22236e9f15c5f8ac450ea1843f463`;
  [terminal receipt](../../data/v7_training_infrastructure_fixtures_receipt.json).
- Actual artifact **16005359484**,4284bytes,
  digest`sha256:56ca097e7cdc5417c07b4c256551740b740ab3ed725abf281f847928c61c8056`,
  CI retention90days. Локально получены aggregate+API metadata, не weights/raw
  checkpoints/корпусные matrices. [Две bounded PR-scope observations](../../data/v7_training_infrastructure_PR_scope_receipt.json)
  зафиксировали0PR runs для соответствующих exact heads; это **не** all-history
  no-exposure certificate. Old OOF/другие workflow_dispatch не отменялись.

### Что реально проверено

|Механизм|Authored проверка|Чего это не доказывает|
|---|---|---|
|TRAIN-only byte reader|SHA+bytes до parse; original order/metadata/inclusive Unicode; durable intent до первого read, alias/wrong SHA/journal failure отклоняются; соседние packets не открываются|Реальный gold551 source не загружен и не прочитан|
|Proposed nested5×3 DAG|Whole source/donor/ancestor components; независимые A/C/outer; auxiliary bridge исключается на обеих сторонах closure; labels не влияют на split|Actual551 identities/class support/feasibility ещё не sealed|
|Weighted optimizer lifecycle|Joint CE/focal versus per-pair streaming gradient accumulation, clipping и update; все pairs/epochs/короткий last batch сохранены|Реальные gold/replay ratio, LR и curriculum качество не выбраны|
|Exact continuation|Every parameter, AdamW moment/step, scheduler state, torchCPU/Python/numpy RNG, cursor, counters и hash-chain совпадают в continuous/interrupted authored runs|Не pretrained/base long-fit и не cross-job/cross-platform гарантия|
|Separate interpreter/native model|Fresh Python interpreter на том же runner; отдельно tiny random native ModernBERT/eager|Не inference artifact и не проверка task transfer|
|Failure/persistence|Partial backward/optimizer/scheduler/journal/save poison object; нет cursor advance/partial checkpoint; SHA/size/path до CPU weights_only load, unsafe fallback запрещён|Не автоматический retry и не право production resume|

В частности, исправленный `scheduler_partial` действительно доходит до exact
инъецированного **post-optimizer** exception и проверяет изменённые веса, запрет
сохранения/продолжения и не сдвинутый committed cursor. Дополнительный180-й
regression сохраняет обратный случай: invalid instance method state должен
отвергаться **до** forward/optimizer. Implementation-код между двумя sources
не менялся. Native/backward fixtures остаются только CPUfp32/stateless scope.

## Ограничения и следующий substantive этап

Этот PASS не доказывает actual gold551 read, sealed actual5×3 identities,
pretrained long-fit/cross-job resume, task throughput/memory/SpanF1/int8 quality,
реальный ансамбль≤530MB или contractual model-mode speed. Research completion,
24k+2.4k generation/96-row semantic admission, curriculum/nestedOOF/freeze/final
VAL пока не выполнены. Research «полдня» не сертифицирован; никаких финальных
VAL/held/merge/runtime promotion/release. Base int8 discrepancy integrity001
остаётся нерешённым отдельным отрицательным наблюдением.
