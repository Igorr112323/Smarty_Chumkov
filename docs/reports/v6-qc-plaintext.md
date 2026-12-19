# V6 — обычные TRAIN-пакеты, точное восстановление

## Действующее решение куратора

Требование шифрованного транспорта для TRAIN/QC evidence отменено. Обычные файлы ветки и CI artifacts разрешены; прежние ограничения storage-only более не являются условиями продолжения. Исходные зашифрованные файлы и все исторические FAIL сохраняются, а не переписываются. Решение: `data/v6_plaintext_curator_authorization.json`.

Оценка приватности куратора: производные синтетические/MT-тексты из репозитория, персональных данных нет.

## Что исполняется следующим

`v6-qc-plaintext.yml`: authored-регрессии, затем один TRAIN-only replay из двух закреплённых успешных registry artifacts. Старые `prepare`/paired TRAIN–VAL entrypoints не вызываются. Raw mixed-role sources и VAL references не читаются. Поля до C1U/P1 восстанавливаются **из записанного provenance**, не из нормализованного среза ответа; исходный forward pipeline должен точно воспроизвести каждый baseline TRAIN row. Неполный P1 или неизвестное происхождение не угадываются.

До replay исходный QC artifact копируется побайтно в исторический CI archive. Проверяются исходные SHA пяти ciphertext registry-файлов и ledger; остальной artifact, включая blind-input ciphertext, сохраняется без расшифровки. Прежние preflight FAIL `47564905803` (reader prefix) и `47568258964` (ложное требование обязательной смены binary targets) остаются FAIL.

Обязательны **весь canonical JSON, все metadata, порядок, SHA256 и byte length**, а не только число строк, labels или совпадение нормализованных координат:

| TRAIN role | Bytes | Исходный полный plaintext SHA256 |
|---|---:|---|
| train-qc | 12 492 552 | `081fc2963d10f6546b1fa4d73f5756886be3b2b0c0dcc95bffc6931cc9dc4d53` |
| gold-qc | 3 215 123 | `346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9` |
| authored6000-qc | 15 808 671 | `66aee6dbf3514a57be5044b1d19319701bf347d690b8e6daf2fae116f1f3d23d` |
| filtered800-qc | 2 054 922 | `fcf72e8382eb52f6d2cd59e01b1c09188d4465e239d7e714969aed9921698f9a` |

Любое несовпадение означает **STOP и отчёт**. Ни подмены источника, ни изменения expected SHA, ни автоматического повторного replay. На FAIL candidate-файлы остаются только диагностикой и не допускаются к обучению.

## Дальнейшая неизменная последовательность

Только после точного восстановления: actual no-fit с независимым target oracle → зарегистрированная QC ablation (label-only и training effects отдельно, все 1300/6000, 9 endpoint изменений отдельно; 18 fresh + 18 exact refits) → silver250 `ai_assisted` с prediction-blind разными A/B стратегиями и арбитражем → nested cross-fitted stacking → единственный final retrain/freeze → один final VAL → обязательный табличный отчёт. Завершённый SELECT не повторяется, held закрыт.

На final freeze решение принимается по OOF: предпочесть tokenFPR≤0,38, если потеря F1≤0,005; иначе оставить лучшую допустимую near-0,40 точку и раскрыть «FPR ~0,40 без запаса». Это не меняет закрытые SELECT/QC grids и не разрешает VAL tuning.

## Текущий статус

Authored CI `47635608231` завершился FAIL (84 теста, 5 failures, 0 errors/skips; причина — отсутствие `run.id` в authored API mock); корпус не открывался, replay не запускался. Saved-JUnit-only diagnosis `47635764464` SUCCESS, без повторного исполнения тестов. [Before/after/reason](../../data/v6_qc_plaintext_authored_incident.json). Фикстура исправлена, добавлен отказ при подмене source-run ID; исходные payload SHA и numerical sources не менялись.

[Нежелательный автоматический PR scope-инцидент](../../data/v6_automatic_legacy_PR_scope_incident.json) сохранён отдельно: старый `metrics` workflow запустился при обновлении draft PR, выполнил structural TRAIN/VAL replay и начал legacy fit; обычная отмена оставила `always()`-шаги, затем применена force-cancel. Появилась legacy `val.json` аннотация. Её numerical payload не декодировался и для selection не использовался; нулевой VAL access/inference за этот интервал не заявляется. В дальнейшем commits с `[skip ci]`, нужные authored/rebuild jobs — manual only; старые workflows/pins не переписаны. Новая final-campaign VAL не выполнена, held закрыт.

Исправленные authored-проверки: **CI `47636147335` SUCCESS, 85 tests / 0 failures / 0 errors / 0 skipped**, manual first attempt; [receipt](../../data/v6_qc_plaintext_fixtures_receipt.json). Это проверка реализации, не воспроизведение корпуса и не качество модели.

### Exact replay закрыт: CI `47636261727` SUCCESS

[Полный source-bound receipt](../../data/v6_qc_plaintext_rebuild_receipt.json), [raw aggregate](v6-qc-evidence/plaintext-exact-rebuild.json).

| Проверка | Результат |
|---|---|
| Полный original plaintext SHA + bytes, все metadata/order | **4/4 exact**, таблица исходных SHA выше; без repin/substitution |
| Baseline full TRAIN row roundtrip | 2584 строк, **0 расхождений**, исходный порядок сохранён |
| Восстановленное recorded C1U provenance | 69 групп / 63 строки; записанных P1 observations нет, missing 0 |
| Proof-only target corrections | **9 TRAIN R1** и **1300/6000 synthetic**, ровно исходные outputs |
| Unresolved в восстановленном TRAIN subset | 46 mismatch + 27 overlap/type queue entries, оставлены без голосования; это не число уникальных ошибок/не noise rate и не более широкий исторический census |
| Original encrypted artifact | Побайтный CI archive `15982420288`; все шесть зарегистрированных encrypted blobs exact, blind-input ciphertext также сохранён |
| Ordinary canonical TRAIN artifact | `15981936605`, digest `sha256:0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640` |
| Fits / inference / метрики / bootstrap в replay | **0**, VAL reference/cache payload и held не открывались этим replay |

Дальше обычный TRAIN-only adapter `run_qc_ordinary_v6.py`: те же target-aware preflight / fit / selection AST; меняются только input admission, subprocess routing и raw evidence export. Ни один старый plan/source hash не repin-ится. Даже исторический комментарий `.gitignore` возвращён к исходным pinned bytes; он не отменяет последнюю явную авторизацию обычных TRAIN files.

Ordinary adapter authored CI **`47637373224` SUCCESS, 121 selected tests / 0 failures / 0 errors / 0 skipped**; [receipt](../../data/v6_qc_ordinary_fixtures_receipt.json). Единственный прежний ciphertext-only exporter test явно deselected как отменённая policy; его старый source/history сохранён, обычный raw export проверяется новым тестом. Предыдущий authored FAIL `47637202773` (два authored draws20 ниже frozen minimum1000 и один retired optional skip) не переписан: [before/after/reason](../../data/v6_qc_ordinary_authored_incident.json). В реальной QC остаются исходные 20000 draws. [Registration PR guard](../../data/v6_ordinary_registration_PR_guard_receipt.json) отменил новый автоматический legacy metrics до structural corpus step, в отличие от ранее раскрытого инцидента.

### Actual target-aware no-fit закрыт: CI `47637490851` SUCCESS

[Receipt](../../data/v6_qc_ablation_target_preflight_receipt.json), [весь report/signatures](v6-qc-evidence/ordinary-actual-target-preflight.json). Все 18 populations проверены до любого нового QC fit; membership/weights/folds/learner не менялись. Сохранены 32 ordinary raw файла (64 737 055 bytes; 26 content-addressed pre-fit matrix files плюс oracle actual/expected и row order), artifact **`15983450862`**, digest `sha256:585e3201a24ae1a0dc9e8aa154663310ded814977d2f5b4d19b0c7be263d365f`.

| Независимая проверка all6000 / 1300 corrections | Actual CI |
|---|---:|
| Candidate rows | 221 300 |
| Binary-label changed rows / pairs | **0 / 0** |
| IoU-quality changed rows / pairs | **15 400 / 1300** |
| Vectors / numerical weights / coordinates / offsets / order | Exact BEFORE=AFTER |
| Actual arrays vs independently derived binary/quality/BEFORE-weight oracle | Exact, обе arms |
| Consumed pretraining channels | vectors, labels, weights; **quality не потребляется** |
| Effective frozen-classifier interface | **Идентичен**; genuine no-op допустим, targets/learner не менялись |
| Fits / inference / detector metrics / bootstrap в actual no-fit | **0** |

### QC OOF закрыт: CI47638961113 SUCCESS

**18 fresh +18 exact refits выполнены**, all exact; retained SELECT models0refits. [Полная таблица](v6-qc-evidence/ordinary-completed-selection-results.md), [receipt](../../data/v6_qc_ablation_receipt.json).

- Principal1300 training contrast: **ΔF1=0 [0;0], ΔtokenFPR=0 [0;0]**, Holm6p=1. Теперь это измеренный замороженный no-op, а не только статический прогноз.
- Отдельный same-prediction label-only эффект nine gold endpoint fixes для retained winner: **ΔF1−.004545 [−.014286;0]**; не приписывается1300synthetic fixes.
- Retained winner на общей QC-reference: **F1 .368182 [.306604;.429908]**, **tokenFPR .397024 [.335399;.457462]**. Это point-winner, не proof цели.50/.40 и не promotion.
- Ordinary raw artifact15984849400,258files/261055800bytes; no fullTRAIN/VAL/held/AI/stacking by that QC run. All old FAILs and scope disclosure stay permanent.

Следующий разрешённый этап — точный prediction-free250, A→seal→B→seal→арбитраж, ai_assisted silver(.2) и отдельный honest OOF increment; затем nested stacking, single final retrain/freeze/VAL и обязательный доклад. [Последняя команда куратора](../../data/v6_final_campaign_authorization.json). Новых согласований не требуется; held остаётся закрытым.
