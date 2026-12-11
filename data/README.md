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

## Fresh lexical candidate — не bundled runtime

[Train/val-only repeat training run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47183317602), source `fee064cea646379b1958ac7e92b5d76d109c51c0`.

Два независимых fresh fit дали одинаковые веса: `fcf9262fb053aa65b9177fb20233190de5c8b7870a8df81eba0d4542fb836cfe`. Train **2584** пар, val **150** пар. Параметры выбирались только на val.

| Candidate val metric | CI result |
|---|---:|
| Span F1 | 0.337079 |
| Token F1 | 0.588647 |
| Token FPR | 0.320464 |

Это воспроизводимость одного lexical candidate, не полная приёмка M16/M17/M19. Сырые TP/FP/FN/TN, формулы, grid, версии и SHA обоих отчётов — в `lexical_candidate_verification.json` и CI artifact `lexical-training-candidate`. Candidate не установлен в runtime, held inference не разрешён; semantic/качество продукта этим training workflow не принимаются.

## Fresh encoder component — repeat success, не качество продукта

[Encoder-component repeat run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47192196289), source `a3f2b6b64c6fa087fe20ee131a8e55da0ab5afda`.

Два отдельных scratch fit дали byte-identical checkpoint: `028e8c7fdabb0683119b12d934e374d1a4c057ea7abf2c446a387e11fab47143`. Tensor SHA: `14fd9769e8e81b4cabf5b3614627161bff53190b46a4cdfe11784204fd0879f8`; отличается от fresh initialization. Веса не скачаны и не установлены в bundled runtime.

Train **2584** пар, val **150** пар. Val diagnostic пересчитан из обоих saved checkpoints на **1374** candidates без gold-based selection и настройки порога.

| Encoder candidate-classification diagnostic | CI result |
|---|---:|
| Candidate F1, не contract Span F1 | 0.172662 |
| Candidate FPR, не contract token/answer/fragment FPR | 0.525213 |

Воспроизводимость подтверждена, но этот baseline не предлагается для runtime: диагностические ошибки раскрыты, contract quality/semantic acceptance не пройдены. Это не принятая head, calibration, полный retrain или закрытие M16/M17/M19. Сырые TP/FP/FN/TN, loss, truncation counts и SHA — в `encoder_candidate_verification.json`; протокол — `docs/encoder_training.md`. Held inference запрещён.
