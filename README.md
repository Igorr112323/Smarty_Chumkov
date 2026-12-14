# SpanVer · проект 117812

Локальная проверка согласованности русскоязычного ответа с документом.

**Полная приёмка не подтверждена.** Исторический поставленный runtime,
исследовательский V6 и ограниченный modern-encoder трек имеют разные
source/head/config identities. Ни archived PASS, ни технический SUCCESS
не являются автоматической квалификацией текущего HEAD.

Stage1 snapshot от 06.12.2026 дополнен отдельным post-stage1 V7 addendum за
07–14.12.2026 и не описывает весь текущий HEAD как V6. См.
[текущий research ledger](docs/reports/current-research-ledger.md): протоколы
разделены, исследования остановлены после WAVE8; WAVE9 не разрешена.

Работа выполняется при финансовой поддержке Федерального государственного бюджетного учреждения „Фонд содействия развитию малых форм предприятий в научно-технической сфере“ (Фонд содействия инновациям) по договору № 20478ГУ/2026 от 13.10.2026, программа „УМНИК“, проект № 117812.

Финальный V6 (reused VAL, не held): SpanF1 **0.324786 [0.207547; 0.440678]**, tokenFPR **0.452830 [0.343919; 0.556159]**. **Обе цели .50/.40 FAIL**. [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832), source `e49ccc244afaa1634d7d8bd66f9b88228e1041e3`. V6 закрыт; research stack не продвинут в runtime. Held не открыт; отдельная явная команда обязательна.

Ограниченный modern-encoder трек завершён:2terminal исхода, из них измерено 2. Ни один кандидат не включён в research pipeline. Technical infeasible не означает F1=0 или невозможность будущего улучшения. VAL/held не открывались.

## Отчётность и доказательства

- [Единый технический отчёт этапа1 / основа НТО](docs/reports/stage1-technical-report.md):
  методика, полный каталог измеренных конфигураций с отрицательными результатами,
  результаты с CI, OOF trade-off и полная матрица требований.
- [STATUS](STATUS.md) и [machine compliance](artifacts/compliance.json) — один
  CI-generated snapshot со scoped evidence, а не старые held/pair-based заявления.
- [Закрытый итог V6](docs/reports/v6-final-campaign.md) сохранён без переписывания.
- [Протокол](docs/protocol.md), [кривая без refit](docs/protocol/stage1-consolidation.md),
  [ограниченный encoder-трек](docs/protocol/modern-encoder-stage1.md).
- [#25: ждёт permissions](docs/releases/windows-publication-readiness.md):
  подготовка публикации, **без ретрая403, Release/tag/asset operations**.

Сборка: [CI49294477927](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49294477927), report-source `5c88dac789306cfd734c9001b71d67a89f75d11f`. Это SHA **редакционной сборки**, не единый заново квалифицированный model/runtime SHA. У каждой таблицы свой исходный CI scope.

## Использование

Lexical core — Python/stdlib, CPU, без сети при обработке. Исторический model
backend имеет отдельные SHA-bound weights/head и зависимости; его scoped
offline delivery подтверждён указанными в отчёте CI, но quality/speed ограничения
не сняты. Исследовательские models не подставляются вместо него автоматически.

```sh
python -m spanver verify --document document.txt --answer answer.txt
python -m spanver serve --host 127.0.0.1 --port 8765
```

Входы UTF-8. Локальный интерфейс — http://localhost:8765; HTTP `POST /verify`
с JSON `{"document":"...","answer":"..."}`. Результат: `spans`, `ai_share`,
`meta`; `start`/`end` — inclusive Unicode code points. `risk` и `confidence`
не являются доказательствами истинности, `ai_share` — не удостоверение авторства.
Для внешнего/проксируемого запуска bind/origin настраиваются отдельно; клиент
не должен обращаться к sandbox-localhost как к серверу браузера пользователя.

Все исследовательские training/evaluation/bootstrap операции выполняются через
зарегистрированные CI workflows. Закрытые stages не перезапускаются для отчёта.
VAL не используется для новых rescue/threshold tuning. Held требует отдельной
явной команды пользователя. Нет разрешения на merge, runtime promotion,
публикацию продукта или ослабление исходных speed/quality/CSP gates.

Архивные документы остаются доступными для аудита и могут описывать другие
данные/контроли. Текущая точка входа — сводный отчёт с точными CI identities;
неизмеренное отмечено как неизмеренное, а не как нулевые ошибки или PASS.
