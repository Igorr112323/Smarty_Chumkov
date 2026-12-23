# Воспроизведение волны 53

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d9143888c9c9974448bf136383ff4206b4db6a019b57f629949a1972a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= 9c83f1a
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
```

## 2. Лаборатория (в `out/`, не коммитится)

- `out/lab53/search53.py` — перечисленная сетка 200 конфигураций (`evidence/grid_open.json`).
- `out/lab53/search53ext.py` — расширенная сетка 416 конфигураций после решения заказчика
  (`evidence/grid_ext_open.json`).
- `out/lab53/d1_53.py` + пересчёт фолдов sklearn `GroupKFold(5)` по `str(min(doc_ids))` —
  D1 победителя и анатомия (`evidence/winner_folds.json`).
- `out/lab53/anatomy53.py` — попарная анатомия добавленных слов (`evidence/anatomy.json`).
- `out/lab53/verify53_rule.py` — сверка инструмента с лабораторией (0 отличий на 701 паре).

Кэш признаков `out/lab51/cache_{val,g3}.jsonl` строится `out/lab51/build_cache.py` на замороженном
продукте.

## 3. Инструмент, тесты, замер

```bash
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m pytest \
    tests/test_rule53.py tests/test_rule52.py tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py \
    tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py \
    tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q        # 115 passed
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule53 dry
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule53 once
```

`dry` — открытые счётчики (`evidence/open_baselines_53.json`); `once` — тринадцатый замер
отложенной части, счётчики (`evidence/rule53_once.json`).
