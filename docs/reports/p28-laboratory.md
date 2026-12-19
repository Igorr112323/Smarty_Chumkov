# P28 — сборка и функциональные испытания

**Внутренний черновик, не отправлять.** [Чек-лист ТЗ](tz-checklist.md). Метрические волны закрыты; новых оценок качества нет, VAL и held не открывались.

## Инвентарь и сборка

| Компонент | Состояние |
|---|---|
| `spanver/module.py` | Лексический `verify`, стандартная библиотека; не идентифицирован как frozen TV0/e6. `spans` содержит `start/end` включительно, `type`, `risk`, `confidence`; `ai_share` — оценка смеси источников, не общий риск галлюцинаций и не авторство. |
| `spanver/cli.py` | `python -m spanver verify` и `serve`. |
| `spanver/api.py` | `GET /`, `/health`, `POST /verify`; web localhost:8765. Исправлен JS-срез через `Array.from`: Python-индексы являются Unicode code points, а не единицами UTF-16. |
| Пакет | `artifacts/spanver-0.2.0.zip`, Python ≥3.10, **364425 байт** (<600000); манифест `artifacts/package.json`, pin `package.sha256`: `8911b0833d3530d93879ab3362317d729a57fd818ad4966facd4d344a1cee532`. Сборка дважды, byte equality и CRC. CI Python 3.10: [50148289105](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50148289105), source `67ecac0ced8a5dfacceb6bbfe2b420ad283d66b8`; [подтверждение в лабораторном CI](p28-package-verification.json). |
| Веса | В ZIP нет больших весов; lexical работает без них. Дополнительный model backend требует отдельные зависимости/энкодер; наличие, размер около 530 MB и работу этой поставки P28 не подтверждает. Части `weights/rubert-tiny2` в дереве — другой отдельный комплект, не свидетельство frozen TV0/e6. Поставка весов отдельно разрешена ТЗ п.4.2. |
| CI | `.github/workflows/package.yml`: push main, PR, ручной запуск; двойная сборка, pin и offline CLI smoke. Релизный tag `v1.0-stage1-lab` закрепляет сборку и отчёт с раскрытыми исключениями P28-CLOSE. |

## Проверки и пробелы

[CI 50148284143](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50148284143), job **154638758552 success**, source `67ecac0ced8a5dfacceb6bbfe2b420ad283d66b8`. Общий workflow **failure** из-за отдельного `public-evidence` job, а не laboratory job. Коммит результатов `4c4c276`. Первый запуск 50148053833 отменён до TRAIN и pytest; до отмены сборка прошла, HTML smoke прерван. Следующий запуск — не повтор метрического теста.

* Из извлечённого ZIP пройдены CLI, localhost `/health`, `/`, POST `/verify` с русским текстом и emoji, согласованность CLI/API, диапазоны `risk/confidence`, тип, границы включительно: [interface JSON](p28-interface.json). HTML получен и содержит исправление, однако **действия настоящего браузера не проверялись**; статическая проверка скрипта не равна browser E2E.
* Фиксированы первые четыре положительные и четыре отрицательные пары по gold в порядке fold-0 TRAIN own-C, источник и hash ID в [TRAIN receipt](p28-train-functional.json). 8/8 CLI вернули корректную структуру; gold использован только для фиксированного состава. Не считались precision/F1 или качество обнаружения. Исходные тексты и ID не опубликованы.
* [pytest receipt](p28-pytest-summary.json): **7 passed, 0 failed, 0 skipped** (`tests/test_api.py tests/test_package.py`). Это не весь набор. `data/ci_test_ownership.json` и `tools/ci_policy.py` предусматривают разные среды и исторические source snapshots; `test_final_numeric_v6.py` имеет sealed-evidence, а semantic acceptance — отдельную область. Запуск всего дерева одним процессом не квалифицирует все исторические профили и может затронуть закрытую область. Все pytest зелёными не заявляются.
* [Ограниченный scan](p28-public-scan.json): 2065 отслеживаемых текстовых файлов, 381 исключён; сигнатур private key/GitHub token/AWS key не найдено. Бинарные форматы, защищённые данные, веса и история Git не исследованы; полная чистота секретов/персональных данных не сертифицирована. Публичный `data/v6_auto_transport.pub.pem` является публичным ключом, не приватным.

## Синтетическая производительность

[Машинное свидетельство](p28-performance.json); GitHub Ubuntu 22.04, Python 3.11.18, 4 vCPU, модель CPU не зафиксирована. Backend lexical; повторяющийся синтетический русский текст, длины в Unicode символах, независимый процесс на сценарий. Cold — первый вызов с инициализацией, warm — последующие; не учитываются сетевой транспорт и запуск интерпретатора. У 2M по одному warm вызову, у меньших — пять. Не гарантия на произвольных данных.

| Ответ / документ, знаков | Cold, с | Warm median / max, с | Порог |
|---|---:|---:|---:|
| 1000 / 1000 | **0.056049** | 0.017475 / 0.017558 | 0.03 с: warm проходит; cold вне метрики по разъяснению заказчика |
| 50000 / 50000 | 0.152949 | 0.113813 / 0.115140 | 1 с |
| 1000 / 2000000 | 2.422098 | 2.348829 / 2.348829 | 60 с |
| 2000000 / 2000000 | 4.513671 | 4.350777 / 4.350777 | 60 с |

## Инцидент автоматического workflow

После push технического коммита GitHub автоматически запустил PR workflow `semantic` [50153912806](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50153912806), завершившийся success. Это не был вручную санкционированный метрический запуск P28-FINISH: workflow штатно запускает pytest на 32 авторских semantic fixtures, без VAL/held. Его численные результаты не извлекались, не использовались для выбора и не объявляются новой оценкой качества. Аналогичный последующий PR-run был отменён при обнаружении. Это автоматическое срабатывание раскрыто отдельно от задания пользователя о закрытых метрических волнах.

## P28-FINISH: трактовка, model-режим и браузер

Заказчик уточнил: ориентиры .03 с/1000 знаков и 60 с/2M относятся к **прогретому вызову** работающего локального процесса, а не к однократной инициализации. Обоснование: измеряется обработка документа, инициализация не зависит от длины; 2000 × .03 = 60; localhost-сервис запускается один раз и загружает веса при запуске. На приведённых выше synthetic lexical нагрузках warm 1k 0.017475 ≤ .03 с, 50k 0.113813 ≤ 1 с, 2M 4.350777 ≤ 60 с; выполнено для этих сценариев. Cold 1k 0.056049 и 2M 4.513671 сохранены отдельно, не подставляются вместо warm. Все значения и максимумы доступны в исходном JSON. [Повтор лабораторного CI](p28-performance-rerun.json) также сохранён отдельно, без замены первого измерения.

Model-режим: [CI 50152344872](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50152344872), job 154653079646, source `fa1fab3aaf6615e6bef80e440b2b105248c0598a`, Python 3.11.18, Linux, 4 vCPU. Отдельные процессы, synthetic данные; assembled `rubert-tiny2`, связанные encoder/head; [все замеры](p28-model-performance.json). Это иной backend, не доказательство идентичности frozen TV0/e6. В model backend используются ограниченный пул кандидатов и усечение токенов при кодировании; время 2M не доказывает полный нейросетевой анализ каждого символа. Пять warm вызовов на 1k/50k; один на 2M.

| Ответ / документ | Cold, с | Warm median / max, с | Наблюдение |
|---|---:|---:|---|
| 1000 / 1000 | 2.434466 | 0.054328 / 0.059514 | warm выше 0.03 с |
| 50000 / 5000 | 2.070670 | 0.275542 / 0.333080 | warm ниже 1 с |
| 2000000 / 2000000 | 12.958104 | 11.005897 / 11.005897 | ниже 60 с, один warm вызов |

Model benchmark job завершился с ошибкой неизменённого speed gate; не скрывается и не переименовывается в успех. Результаты синтетические, без измерения качества, VAL/held.

Проверка web выполнена на уровне HTTP/HTML; ручная браузерная проверка — инструкция, не утверждение о её выполнении:
1. Распаковать ZIP, в каталоге распаковки запустить `python -m spanver serve --host 127.0.0.1 --port 8765`.
2. Открыть `http://localhost:8765`, вставить документ и ответ с различающимся числом, например документ «Завод выпустил 10 деталей», ответ «Завод выпустил 1000 деталей».
3. Нажать «Проверить», увидеть фрагмент, координаты и риск; при отсутствии выделения попробовать другую пару. Для emoji перед фрагментом проверить индексы по Unicode code points с включительным концом.

Исправлена диспетчеризация: `public-evidence` не принимает `p28-...` как числовой ID старого CI. P28 job [50152350379](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50152350379) и весь run success; `public-evidence` на P28 пропущен по назначению. Публикация для числового ID дополнительно проверена: [CI 50154255321](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50154255321), `public-evidence` job 154659810048 success, обработан публичный `python-package` из 50148289105.

[Скан истории](repo-cleanliness.md) частичен и фиксирует пути кандидатов; полная чистота не установлена. При обработке patch ошибочно затронут ранее ограниченный локальным доступом AI250, подробности и ограничения в самом отчёте. Доступные профили регрессии [50152720928](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50152720928) выполнились раздельно: Python 3.10 и 3.11 каждый дали в clean **1850 passed / 4 failed / 0 xfailed**, full **2307 passed / 4 failed / 0 xfailed**, без ошибок сбора и skips. Те же четыре failure повторяются в профилях; профили и версии перекрываются, складывать их нельзя. Выделенные V7 профили: current training 167 passed, historical sealed 381, modern current 39, integrity historical 53; [полученные JUnit-счётчики и имена](p28-regression-receipt.json). V6 historical job отдельно завершился ошибкой контроля source drift до численного теста. Полный единый зелёный набор не заявляется: ownership registry разделяет источники и окружения и хранит V6 numerical как sealed historical evidence.

Четыре ошибки в исходном CI 50152720928 — два governance-теста об отсутствии `git push`/`git commit` во всех workflows (нынешние исследовательские workflows предусматривают запись результатов) и два исторических теста прежней формы `metrics.yml` (текущая закрытая конфигурация не разрешает автоматическое переоткрытие метрик). Исправлять эти ожидания удалением защит или вновь разрешать VAL ради зелёного статуса нельзя. Эти узлы ограниченно идентифицированы, но тесты не помечены как passed и их исключение не превращает полный набор в зелёный.

## P28-CLOSE — карантин и профиль

Четыре конкретных теста из CI 50152720928 помечены `xfail(strict=True)` с индивидуальными причинами: `test_workflow_matrix_and_mandatory_unmasked_acceptance` и `test_closed_V6_workflow_is_byte_exact_but_no_longer_executable` — старый общий запрет git-write конфликтует с позднее разрешёнными evidence publishers; `test_no_schedule_and_both_automatic_events_use_the_actual_reviewed_input_import_closure` и `test_held_job_requires_authentic_manual_event_and_validates_reason_before_protected_IO` — старые ожидания автоматических metrics и ручного held заменены полным закрытием workflow. Проверки не называются passed; XPASS — ошибка. Исторический V6 source-drift job зафиксирован отдельно как retired/quarantine, без изменения его guard.

Одна попытка профилирования synthetic 1k: [CI 50156360180](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50156360180), [cProfile receipt](p28-model-profile.json), cold 1.931 с, один профилированный warm 0.0768 с (профилирование добавляет накладные расходы). Внутри вызова ensemble около .073 с cumulative; feature_table .049 с, в том числе answer_token_features .033 с; model infer .027 с. Вложенные cumulative величины не складываются. Безопасной тривиальной правки с доказанной неизменностью вывода профиль не показал, runtime не менялся. Не заявляем, что весь расход строго постоянен.

`bench.yml` переведён на явно названный `--enforce-tz`: максимальный warm на 50k ≤1 с, на каждом 2M сценарии ≤60 с, warm rate 50k/50 ≤.03 с/1000; 1k остаётся отдельной диагностикой. Старый `--enforce`, старые per-scenario результаты и `all_pass` сохранены: исключение короткого model 1k из нового gate — осознанное изменение прицела по решению заказчика, не доказательство, что его warm .054 ≤.03. Оба режима не называются frozen TV0/e6.

## Результат P28-CLOSE и оставшиеся оговорки

[CI 50156899799](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50156899799): каждый full Python 3.10/3.11 — **2307 passed, 0 failed, 4 xfailed**, clean — **1850 passed, 0 failed, 4 xfailed**; 4 xfail — строго указанные выше исключения, одинаковые в перекрывающихся средах. Эти числа не суммируются. Сводка JUnit: [p28-close-regression.json](p28-close-regression.json). Сам CI по-прежнему красный: существующий контроллер требует нулевых skips и считает xfail в JUnit как skip; кроме того, V6 исторический drift job — quarantine. Его guard не ослаблен. Поэтому «все pytest зелёные» не заявляется; пользователь разрешил закрытие с явно перечисленными исключениями. Отдельные исторические и специализированные файлы — в разбивке ниже, а не в счёте full.

[Speed CI 50156365931](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50156365931) оба job success по новому warm TZ gate; старый model `all_pass=false` сохраняется. Текущий source был `1231e40`; [model JSON](p28-close-benchmark-model.json), [lexical JSON](p28-close-benchmark-lexical.json). Короткий model 1k по-прежнему больше .03 с: первичный warm median .054328 с, повтор .052839 с; это не маскируется оценкой rate с 50k. 50k/2M model primary .275542 / 11.005897 с, lexical primary .113813 / 4.350777 с; исходные cold и условия выше.

Согласованная заказчиком область проверки репозитория исключает защищённые payload. 28 путей из первичного списка совпадений пока не классифицированы; их [список и denylist](repo-cleanliness.md) сохранены. Личные данные в безопасной выборке исходников не подтверждены; неизвестные пути не выдаются за личные и не удалялись, решение о дальнейших действиях за заказчиком.

По инструкции P28-CLOSE задача 5 закрывается с этими раскрытыми исключениями; это не означает полную проверку всех исторических данных, положительный CI целиком или приёмку научруком. Пакет lexical не идентифицирован как frozen TV0/e6.

## Непосредственно остаётся

Ручной браузер — по инструкции, не блокер по решению заказчика. Неоднозначные пути остаются на решение заказчика; результаты и quarantine выше. Новые метрики на VAL/held не разрешены.

Исследовательский контекст: frozen TV0/e6 external TRAIN outer-OOF `.369230769`; P25 `.375` — adaptive TRAIN outer-OOF; P26 `.306122` — однократный исторически использованный VAL; `.694/.304` — референс, требующий подтверждения научрука. Эти значения не являются качеством доставленного lexical runtime.

## Полная разбивка owner-владельцев за пределами clean/full

Registry: `data/ci_test_ownership.json`, 206 файлов: clean 125, full 34, остальные 47 ниже. Это census файлов, не число тестов; source и среды различаются. Не запускались protected-метрики и не исполнялся sealed numerical файл. Успешные job не превращаются в новые pytest PASS там, где использован только исторический guard.


- **annotation-browser** (1): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_new_human_v6_browser.py`.

- **p1a3-ac-evidence** (1): не запускался: отдельный научный evidence owner вне P28. Файлы: `tests/test_v7_ac_saved_evidence.py`.

- **p1b-design-historical** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_v7_greedy_set_spec.py`.

- **retained-auto_label_qc_plan_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_auto_label_qc_plan_v6.py`.

- **retained-contract40_completion_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_contract40_completion_v6.py`.

- **retained-contract40_existing_audit_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_contract40_existing_audit_v6.py`.

- **retained-contract40_reporting_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_contract40_reporting_v6.py`.

- **retained-contract40_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_contract40_v6.py`.

- **retained-qc_ordinary_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_qc_ordinary_v6.py`.

- **retained-qc_preflight_completion_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_qc_preflight_completion_v6.py`.

- **retained-qc_target_completion_v6** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_qc_target_completion_v6.py`.

- **retained-stage1_modern_encoder** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_stage1_modern_encoder.py`.

- **retained-v7_engineering_pilot** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_v7_engineering_pilot.py`.

- **retained-v7_engineering_pilot_002** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_v7_engineering_pilot_002.py`.

- **retained-v7_preparation** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_v7_preparation.py`.

- **retained-v7_window_scope** (1): исторический/retained owner по registry; отдельного нового pytest в этом CI нет. Файлы: `tests/test_v7_window_scope.py`.

- **semantic** (1): не повторялся: запрет новой метрической волны; ручной браузер не требуется. Файлы: `tests/test_semantic_acceptance.py`.

- **v6-historical** (1): retired/quarantine: source-drift job failed до pytest; guard неизменён. Файлы: `tests/test_final_campaign_v6.py`.

- **v6-numerical-sealed-evidence** (1): исторический sealed evidence, новый numeric pytest запрещён. Файлы: `tests/test_final_numeric_v6.py`.

- **v7-integrity-historical** (1): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_integrity.py`.

- **v7-modern-current** (4): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_common_fit.py`, `tests/test_v7_token_model.py`, `tests/test_v7_wave5_boundary.py`, `tests/test_v7_wave5_fit.py`.

- **v7-sealed-historical** (16): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_legal_prepare.py`, `tests/test_v7_next_product_sweep.py`, `tests/test_v7_parallel_product_sweep.py`, `tests/test_v7_wave5.py`, `tests/test_v7_wave5_close.py`, `tests/test_v7_wave5_finish.py`, `tests/test_v7_wave5_last_close.py`, `tests/test_v7_wave5_mechanical_close.py`, `tests/test_v7_wave6_common.py`, `tests/test_v7_wave6_finish.py`, `tests/test_v7_wave6_recovery.py`, `tests/test_v7_wave7_error_navigation.py`, `tests/test_v7_wave7_error_results.py`, `tests/test_v7_wave7_selection.py`, `tests/test_v7_wave7_selection_continue.py`, `tests/test_v7_wave8_fixed_policy_gate.py`.

- **v7-training-current** (2): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_checkpoint.py`, `tests/test_v7_streaming_mil.py`.

- **v7-training-historical** (1): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_training_infrastructure.py`.

- **v7-wave2-current** (4): соответствующий профиль job в CI 50156899799 success; исторический/current scope не смешивать. Файлы: `tests/test_v7_fit_engine.py`, `tests/test_v7_learning.py`, `tests/test_v7_runtime_continuation.py`, `tests/test_v7_stacking.py`.
