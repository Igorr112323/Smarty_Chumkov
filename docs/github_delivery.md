# GitHub delivery проекта 117812

## Источники истины

- Issues M1–M20: #8–#27; D1–D12: #28–#39; инфраструктура: #40–#49.
- Протокол: [protocol.md](protocol.md). Данные: [data_registry.md](data_registry.md).
- Цифры качества — только JSON-артефакты Actions с source SHA, dataset SHA, run URL и сырыми счётчиками.
- Документы старых экспериментов в `artifacts/` — исторические, не текущая приёмка и не подтверждение выполнения договора.

Работа идёт в фиксированной ветке Arena `arena/a09b0669-smarty-chumkov`, а не через запрещённое для сессии переключение на `fix/*`. Каждый commit начинается с `#issue`, PR ссылается на задачи. Ни один активный workflow не коммитит напрямую в main. Старые исследовательские workflow с автокоммитами/подавлением ошибок вынесены из `.github/workflows` в `docs/legacy_workflows` как архив, не исполняются Actions.

## Конвейер

| Workflow | Назначение | Что НЕ означает зелёный статус |
|---|---|---|
| ci.yml | Python 3.10/3.11 × clean/full; unit/regression, JUnit | Не заменяет semantic/metrics acceptance |
| semantic.yml | Каждый заранее записанный oracle — отдельный pytest; JSON + JUnit | Нельзя маскировать провалы xfail или continue-on-error |
| metrics.yml | PR: train/val; manual/nightly: отдельный held-acceptance | Val никогда не закрывает held M1–M6 |
| train.yml | Manual: два fresh lexical candidate fit на SHA-pinned train/val, сравнение весов/метрик; PR: policy fixtures | Не полный runtime retrain, не model-delivery и не разрешение held inference |
| train-encoder.yml | Manual: scratch encoder component, два отдельных fit, tensor/file SHA и повторный val diagnostic из saved checkpoints; PR: synthetic policy | Candidate classification не contract F1; ни encoder-only успех, ни old checkpoint не очищают весь runtime |
| bench.yml | Изолированные сценарии, оба реальных backend; cold/warm, ошибки и таймауты | Отсутствующая head — ошибка, не подмена lexical-результатом |
| package.yml | Две независимые ZIP-сборки, SHA-pin, CRC, clean offline smoke | Пока не проверен retrain-цикл, M16 полностью не закрыта |
| exe.yml | Две Windows build, byte equality + запуск вне checkout без Python в PATH, SHA/размер | Начальный exe включает lexical runtime, не обещает встроенный torch |
| dashboard.yml | STATUS.md/HTML из Actions одного SHA; Pages после разрешённого merge | Нет артефакта — NOT VERIFIED, а не успех |
| release.yml | PR: отказ неполным snapshots/assets; manual: проверка и публикация полного same-SHA Release | Наличие YAML и зелёная policy-проверка не означают выпущенную/принятую модель |

Сборка ZIP использует фиксированные timestamps/permissions, DEFLATE и строгий десятичный лимит из ТЗ. Изменение runtime требует:

```sh
python tools/build_package.py --out out/package --update-pin
```

Новый `package.sha256` должен попасть в тот же PR. CI **никогда не перезаписывает эталон перед сравнением**: сравнение с только что перезаписанным pin было бы фиктивной проверкой. Автоматическое обновление выполняет явная builder-команда, проверка — отдельная.

Для локальной unit-проверки:

```sh
python -m venv .venv
# Linux/macOS; Windows: .venv\Scripts\python
.venv/bin/python -m pip install -r requirements-ci.txt
.venv/bin/python -m pytest -q -m 'not semantic'
.venv/bin/python -m pytest -q -m semantic
```

Full environment устанавливается из `requirements-ci-full.txt`; clean доказывает отсутствие ML-зависимостей. Исключение semantic из unit job не исключает его из PR: отдельный semantic workflow остаётся обязательным, красным при провале.

## Доска, gate и release

Доска Projects V2 отслеживается в #48. API создания Projects вернул `Resource not accessible by integration`; требуется переподключение GitHub в Arena с Projects read/write. Issues уже существуют, повторно создавать их нельзя.

Порядок gate: M19 → M7 → M1 → M4 → M9/M17 → M2/M3 → M8 → M10–M12 → M13–M15 → M16/M18 → M20. Добавление теста не закрывает метрику; красные product gates не разрешают merge.

Releases (#49) нельзя объявлять готовыми до успешных acceptance одного source/config SHA. Полный release обязан содержать ZIP, model head, отдельные веса, Windows exe, SHA256SUMS и ссылки на runs. Неполный lexical-only набор не публикуется как договорная поставка. `release.yml` — manual-only fail-closed конвейер: требует успешные same-SHA package/model/exe/dashboard runs, все M1–M20 закрыты в snapshot, полный набор активов и SHA256SUMS. Пока отсутствует model delivery и совокупная приёмка, выпуск блокируется; наличие этого YAML не закрывает #49.

GitHub milestones не поддерживают комментарии как issues. Дневной журнал ведётся issue-комментарием #40 с milestone и ссылками на PR/runs; описание milestone может ссылаться на этот журнал. Не выдавать такой журнал за несуществующий milestone-comments API.
