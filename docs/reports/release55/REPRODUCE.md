# Воспроизведение волны 55

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d9143888c9c9974448bf136383ff4206b4db6a019b57f629949a1972a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= 3b3c07d
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
```

## 2. Лаборатория (в `out/`, не коммитится)

- `out/lab51/build_cache.py` — кэш признаков `out/lab51/cache_{val,g3}.jsonl` на замороженном продукте
  (после сброса песочницы пересобирается первым делом); библиотеки `out/lab51/lib51.py`,
  `out/lab53/lib53.py` (конвейер чемпиона: rule48 + склейка M-adjacent(G=1)), `out/lab55/lib55.py`
  (рычаг волны: флаг добора поверх rule53 — сигналы wu-ответа / wu-предложения / противоречие чисел /
  отрицание-уверенность, спан top-ns C1-предложений или весь ответ при wu ≥ 0,82).
- `out/lab55/diag55.py` — диагностика п. 1: резерв непомеченных пар, срабатывания сигналов, эталон
  чемпиона (`evidence/diagnostics_open55.json`).
- `out/lab55/search55.py` — сетка 364 конфигураций + чемпион, гейты G1–G4 (основное и строгое
  прочтение), crit_f1, отличия от rule53 (`evidence/grid_open55.json`).
- `out/lab55/diag_flags.py` — куда попадают добавленные флаги (TP/FP-спаны) и статика сетки
  (`evidence/flag_landing55.json`).
- `out/lab55/baselines_folds.py` — полные счётчики базы/чемпиона на открытых срезах и D1-фолды sklearn
  `GroupKFold(5)` по `str(min(doc_ids))` (`evidence/folds_diag55.json`); санити: у чемпиона D1 = 3/5.

## 3. Замер

Не выполнялся: по плану §4 победителя, отличающегося от rule53 и прошедшего G1–G5, нет — честный
отрицательный без замера. Счётчик замеров отложенной части остаётся 14 (раскрыты в README §6);
`tools/rule53.py` — действующая поставка, её `once` в волне 55 не вызывался.
