# Воспроизведение волны 54

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d9143888c9c9974448bf136383ff4206b4db6a019b57f629949a1972a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= 80179bf
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
```

## 2. Лаборатория (в `out/`, не коммитится)

- `out/lab54/diag54.py` — диагностика п. 1: вложенные/перекрывающиеся спаны в выходе правила 53,
  тождество A/B/A+B, эталонные числа чемпиона (`evidence/diagnostics_ab.json`).
- `out/lab54/search54.py` — сетка 75 конфигураций: A/B/A+B, `M-punct(L)` L=1…5, `t_span` 0,26…0,36,
  комбинации 2×3 (`evidence/grid_open.json`).
- `out/lab54/winner54.py` — анатомия победителя и D1-фолды sklearn `GroupKFold(5)` по
  `str(min(doc_ids))` (`evidence/winner_folds.json`).
- `out/lab54/verify54_rule.py` — сверка инструмента с лабораторией (0 отличий на 701 паре).

Кэш признаков `out/lab51/cache_{val,g3}.jsonl` строится `out/lab51/build_cache.py` на замороженном
продукте; библиотеки `out/lab51/lib51.py`, `out/lab53/lib53.py`, `out/lab54/lib54.py`.

## 3. Инструмент, тесты, замер

```bash
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m pytest \
    tests/test_rule54.py tests/test_rule53.py tests/test_rule52.py tests/test_rule50.py tests/test_rule49.py \
    tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py \
    tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q   # 125 passed
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule54 dry
PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 /tmp/venv_pin/bin/python -m tools.rule54 once
```

`dry` — открытые счётчики (`evidence/open_baselines_54.json`); `once` — четырнадцатый замер
отложенной части, счётчики (`evidence/rule54_once.json`).
