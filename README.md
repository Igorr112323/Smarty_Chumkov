# SpanVer · проект 117812

Локальная проверка русскоязычного ответа по документу-источнику.

**Статус:** выполнение договора не подтверждено. Старые отчёты и численные заявления предыдущего HEAD не являются текущей приёмкой. Наблюдаемые результаты публикуются в [Actions](https://github.com/Igorr112323/Smarty_Chumkov/actions), [STATUS.md](STATUS.md) и CI-dashboard; отсутствие измерения означает отсутствие подтверждения.

## Запуск

Python 3.10+, CPU. Lexical runtime использует только стандартную библиотеку:

```sh
python -m spanver verify --document document.txt --answer answer.txt
python -m spanver serve --host 127.0.0.1 --port 8765
```

Файлы — UTF-8. Веб-интерфейс: http://localhost:8765; HTTP `POST /verify` с JSON `{"document":"...","answer":"..."}`. Результат содержит `spans`, `ai_share`, `meta`. Символьные `start`/`end` — с нуля, последний символ включён; `risk`/`confidence` — в диапазоне от нуля до единицы.

Это описание интерфейса, **не утверждение о пройденных M7/M9/M13–M15**. В частности, защита HTTP-входов и честность модельных признаков отслеживаются отдельными незакрытыми задачами.

Модельный backend существует, но до восстановления head, происхождения весов и переобучения на чистом registry **не считается готовой поставкой**. Не подменять его lexical-результатами. `model_head.json` и clean-clone model smoke отслеживаются в [#24](https://github.com/Igorr112323/Smarty_Chumkov/issues/24).

## Воспроизводимость и данные

- [Зафиксированный протокол](docs/protocol.md): IoU, токены, формулы, confusion matrices, semantic oracles.
- [Data registry](docs/data_registry.md): исправление D2/D3, карантин, SHA, train/val без чтения held.
- [Runtime provenance](docs/runtime_provenance.md): обязательная цепочка всех learned компонентов и проверка evidence в CI до held; полной чистой модели пока нет.
- [GitHub delivery](docs/github_delivery.md): PR/CI, clean/full окружения, сборка и ограничения acceptance.
- [Issues](https://github.com/Igorr112323/Smarty_Chumkov/issues): задачи и фактический ход работ.

```sh
python -m pip install -r requirements-ci.txt
python -m pytest -q -m 'not semantic'
python -m pytest -q -m semantic
python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
python tools/evaluate_protocol.py --dataset out/data/val.jsonl --split val --output out/metrics/val.json --enforce-targets
python tools/build_package.py --out out/package --update-pin
```

Красный semantic/metrics gate — зафиксированный дефект, не повод выключать проверку. Принятый структурный freeze и отдельная проверка protected-access journal закреплены в [data/README.md](data/README.md). Отсутствующий или изменённый approval/fingerprint обязан блокировать разработку, а не вызывать локальное чтение held.

Unit suite использует synthetic fixtures и Python corpus-open guard, наследуемый Python subprocess. Обнаруженные корпусные чтения прежней suite без журнала раскрыты в [data registry](docs/data_registry.md#unit-suite-synthetic-fixtures-и-запрет-корпусных-чтений); старые unit runs не считаются доказательством полной изоляции. Guard — не OS sandbox и не очищает legacy calibration/weights.

`train.yml` вручную обучает и повторяет **кандидата** лексического ранкера только на утверждённом train/val; он не заменяет runtime автоматически и не доказывает чистоту старых v26/encoder/calibration. `train-encoder.yml` отдельно проверяет scratch encoder component, byte/tensor SHA и val diagnostic из сохранённых checkpoint; [протокол эксперимента](docs/encoder_training.md) фиксируется до fit. Это не полный model retrain/поставка и не разрешение held inference. Подробности и команды — в [data registry](docs/data_registry.md).

**Запрещено** выбирать модели, пороги и калибровку по held. Защищённые данные доступны только отдельному журналируемому nightly/manual acceptance. Архивные `artifacts/` сохранены для аудита; их старые отчёты не описывают текущую готовность.

Целевые значения договора и запас фиксируются в protocol; текущих чисел качества в README нет намеренно — только измерения из CI могут стать подтверждением. Публикация полного GitHub Release, включая обязательный Windows exe и отдельные веса, разрешена после зелёной совокупной приёмки, не по локальному обещанию.
