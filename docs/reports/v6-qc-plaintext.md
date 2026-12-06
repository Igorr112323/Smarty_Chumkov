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

Совпадение четырёх plaintext payloads **пока не доказано**; следующий запуск — единственный exact replay. Успешного actual no-fit, результатов QC, silver250, stacking, final freeze/VAL нет. Никакой прирост качества не заявлен.
