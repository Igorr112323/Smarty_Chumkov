# Воспроизведение волны 57

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= коммит волны 57
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
python3 -m tools.wave41_gen    # -> out/lab41/wave41_v2_pairs.jsonl, sha c9908562...032d7e, 6 428 963 байта
```

## 2. Лаборатория (в `out/`, не коммитится)

- `out/lab51/build_cache.py` — кэш признаков `out/lab51/cache_{val,g3}.jsonl` на замороженном продукте;
  `out/lab56/build_cache_w41.py` — кэш `out/lab56/cache_w41.jsonl` для 900 точечных пар wave41.
  Библиотеки: `out/lab51/lib51.py`, `out/lab53/lib53.py` (конвейер чемпиона), `out/lab56/lib56.py`
  (рычаги волны 56), `out/lab57/lib57.py` — `transform57(pair, feat, lever2, max_spans, t_loc2, t_span)`:
  конвейер правила 53 с `t_span` как параметром базы (вето спанов: `wsent ≥ t_span`, фильтр кандидатов
  локализации `score ≥ t_loc` и `≥ t_span`) + рычаг 2 (если включён) + аддитивный добор
  предложений-фрагментов lib56. Верификация до поиска: `(off, 1, 0,30)` ≡ `rule53.transform` и
  `(off, 1, 0,32)` ≡ `rule54.transform` — по 0 отличий на 701 паре.
- `out/lab57/diag57_hypothesis.py` — диагностика предпосылки гипотезы: веса предложений расширений
  рычага 2 в грязных/чистых парах, выжившие/снятые вето спаны (`evidence/hypothesis57.json`).
- `out/lab57/search57.py` — сетка 48 конфигураций lever2 × max_spans × t_loc2 × t_span на val/g3/wave41,
  строгие гейты G1–G4 (основное и строгое прочтение), crit_f1, improves_w41, отличия от rule53
  (`evidence/grid_open57.json`).
- `out/lab57/diag57_landing.py` — куда попадают отличия кандидата rule57 от правил 53 и 54
  (координаты, слова, попадание в эталон) (`evidence/landing57.json`).
- D1-фолды sklearn `GroupKFold(5)` по `str(min(doc_ids))` (111/110/110/110/110) для трёх прошедших
  конфигураций (`evidence/folds57.json`); решение отбора с коллизией «уже измеренный кандидат»
  (`evidence/selection57.json`); изоляция и дайджесты (`evidence/data_isolation57.json`).

## 3. Кандидат и замер

```bash
/tmp/venv_pin/bin/python -m pytest tests/test_rule57.py tests/test_rule54.py tests/test_rule53.py \
    tests/test_rule52.py tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py \
    tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py \
    tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py \
    tests/test_package.py -q          # 139 passed (125 прежних + 14 новых)
/tmp/venv_pin/bin/python -m tools.rule57 dry  --out out/rule57   # открытые счётчики, ДО замера
/tmp/venv_pin/bin/python -m tools.rule57 once --out out/rule57   # ОДИН 15-й замер отложенной части
```

`dry` пишет `out/rule57_open.json` (открытые счётчики кандидата и эталонов 42b…54) и не читает
отложенную часть. `once` восстанавливает held-351 из git blob
`f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1a`, сверяет дайджесты (`27be1f7e…8ea981`, 2 394 677 байта),
измеряет один раз и пишет ТОЛЬКО агрегатные счётчики в `out/rule57_once.json`; содержание отложенной
части не читается и не печатается. Пятнадцатый замер уже проведён в этой волне — повторно `once`
запускать нельзя (ограничение «hold-out измеряется один раз на кандидата»).

## 4. Правило поставки (зафиксировано до замера, план §5–§6)

Закрытая строка ⇔ Фрагменты cov ≥ 0,50; Токены tokf ≥ 0,50 И tokr ≤ 0,40; Ответы ansf ≥ 0,58 И
ansr ≤ 0,37. Порядок: больше закрытых строк → меньше сумма зазоров к порогам → чемпион rule53.
Итог 15-го замера: закрытых строк 1 = 1 («Ответы»), сумма зазоров rule57 0,042049 > 0,037557 у
rule53 → **поставка остаётся на `tools/rule53.py`**; `tools/rule57.py` — инструмент замера, не поставка.
