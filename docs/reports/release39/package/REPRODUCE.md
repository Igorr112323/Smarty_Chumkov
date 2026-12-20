# Воспроизведение серии 39

Всё ниже выполняется из корня репозитория тем же интерпретатором (Python 3.11+
для рантайма; для обучения нужны `numpy` и `scikit-learn`).

## 1. Данные

```bash
python3 tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
```

Ожидаемые суммы (реестр `data/frozen_manifest.json`, `all_pass = true`):

| файл | sha256 |
| --- | --- |
| `out/data/train.jsonl` | `9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a` |
| `out/data/val.jsonl` | `d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6` |

Канонический вид отложенной выборки (351 пара, 248 фрагментов):

```bash
python3 -c "from tools.contract37 import canonical; print(canonical())"
```

даёт `27be1f7e…` (см. `tools/contract37.py`).

## 2. Обучение и экспорт весов

```bash
python3 tools/final39_train.py --write
```

* учит две модели (пара «ответ/документ» и вероятность покрытия блока) на
  `out/data/train.jsonl`;
* выбирает пороги только на `out/data/val.jsonl`;
* проверяет совпадение рантайма и обучающей библиотеки (расхождение ≤ 2.3e-16);
* пишет `spanver/final39.zlib` и `docs/reports/release39/training.json`.

Ожидаемая сумма весов:

| файл | sha256 |
| --- | --- |
| `spanver/final39.zlib` | `894150bb371cc8cbfc3ca0732ea172680ff3c67349503030d87951223b447b69` |

## 3. Заморозка и одна финальная проверка

```bash
python3 -B tools/final39_exam.py freeze  --trial trial3
python3 -B tools/final39_exam.py gate    --trial trial3
python3 -B tools/final39_exam.py confirm --trial trial3
```

`freeze` фиксирует конфигурацию (сумма всех весов, порогов, признаков, данных и
исходников рантайма), `gate` и `confirm` — два независимых агрегатных замера на
отложенной выборке; содержимое пар не выводится и не сохраняется, в журнал
пишутся только счётчики TP/FP/FN/TN. Записи лежат в
`docs/reports/release39/exam/trial3/`.

Замороженная конфигурация: `5012bf4eb7e35e3cd502939177c43c6e2584c74b40465efb8c0401e183e57b81`.
Отпечатки замеров: `gate` — `c6d84133369a031bb6e69d9638898d55c9b14dc25a59972800709ec57e74deca`,
`confirm` — `eacd92a50e39c8048f4e55a2142aa9c62007dcbce0909230fefcba898e0568ee`;
совпадение подтверждено (`identical: true`).

## 4. Сборка пакета

```bash
python3 tools/build39.py --out artifacts/release39
```

Пакет собирается детерминированно (фиксированные даты и порядок файлов), поэтому
две сборки из одного дерева дают одинаковые байты; суммы — в
`artifacts/release39/SHA256SUMS` и `artifacts/release39/package.json`.

## 5. Проверка поставки

```bash
python3 -m spanver.release39_cli version
printf '%s\n' '{"id":"t","answer":"Париж — столица Франции.","document":"Франция, Париж."}' \
  | python3 -m spanver.release39_cli verify
```
