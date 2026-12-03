# Data registry — CI freeze

Автоматически создано `tools/summarize_data_release.py`; числа не редактировать вручную.

Версия: `data-v4.1.0`. [Acceptance run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47175887634), source `7ab3c3227bdad4f2514bbca6e883a783dae8a301`.

Это структурный QC, не семантическая приёмка модели и не заявление о ручной проверке синтетики. Все исходные наблюдения held сохранены; positive annotation aggregation P1 раскрывается ниже.

| Split | Пар | Спанов | Нормализованных повторов | QC |
|---|---:|---:|---:|---|
| train | 2584 | 1940 | 0 | pass |
| val | 150 | 49 | 1 | pass |
| held | 351 | 248 | 2 | pass |

Карантин train: **167** наблюдений. Причины и SHA — в manifest/артефактах run. Пересечения между splits:

| Пара splits | Document keys | Pair IDs | Document+answer |
|---|---:|---:|---:|
| held / train | 0 | 0 | 0 |
| held / val | 0 | 0 | 0 |
| train / val | 0 | 0 | 0 |

Число наблюдений, затронутых P1: `{"held": 4, "train": 0, "val": 0}`.

## SHA-256 выходов

| Файл | SHA-256 |
|---|---|
| train.jsonl | `9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a` |
| val.jsonl | `d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6` |
| held351_v4.jsonl | `27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981` |

В Git хранятся только публичные fingerprints, SHA-manifest, QC и run identity. JSONL выходы — CI artifacts; защищённый held не загружается для разработки.

Development-команда без чтения held:

```sh
python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
```

Старые модели **не** становятся чистыми после фильтрации данных. Следующий gate — независимая semantic acceptance и переобучение только на этом train/val registry.

## Проверка protected-access journal

[Structural-only verification run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47180263251), source `1b978ed212341a7ad21dcf57683afd1dd12586a6`.

`protected-access-v2`: intent **1**, authorized **1**, audit **pass**; выходные SHA совпали с утверждённым freeze.

Intent сохраняется через flush/fsync до открытия для SHA; порядок дополнительно проверяется синтетическими regression-тестами. Прежние журналы, записанные после SHA, не подтверждают log-before-hash задним числом. Это не приёмка модели и не разрешение использовать held для настройки.
