# Воспроизведение волны 52b

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d9143888c9c9974448bf136383ff4206b4db6a019b57f629949a1972a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= 0655ab8
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
```

## 2. Пересчёт критерия (без прогонов модели для отбора)

Источник — закоммиченный `docs/reports/release52/evidence/diagnostics_open.json` волны 52 (61
конфигурация, счётчики открытых срезов). Скрипт пересчёта `out/lab52b/recompute52b.py` (в `out/`,
не коммитится) воспроизводит `out/lab52b/recompute.json`: арифметика crit_f1 и гейтов G1/G2/G3
по сохранённым счётчикам, правило ничьих → победитель `adj[off,B200]`.

## 3. Инструмент, тесты, сверка

```bash
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m pytest \
    tests/test_rule52.py tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py tests/test_rule47.py \
    tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py \
    tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q        # 101 passed
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule52 dry
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule52 once
```

`dry` — открытые счётчики (копия в `evidence/open_baselines_52b.json`); `once` — двенадцатый замер
отложенной части, счётчики (копия в `evidence/rule52_once.json`). Сверка инструмента с лабораторией
(0 отличий на 701 паре) — скрипт `out/lab52b/verify52_rule.py` по кэшу `out/lab51/cache_{val,g3}.jsonl`
(строится `out/lab51/build_cache.py` на замороженном продукте).
