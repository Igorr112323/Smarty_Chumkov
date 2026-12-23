# Воспроизведение волны 56

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d9143888c9c9974448bf136383ff4206b4db6a019b57f629949a1972a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= cafcf2b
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
  (рычаги волны: `base_rule53(feat, answer, lever2)` — конвейер правила 53 с расширением узкого спана
  продукта до границ содержащего C1-предложения; `add_sentences(base, …)` — аддитивный добор
  предложений-фрагментов по убыванию wu с nonov и порогом `t_loc2`).
- `out/lab56/diag56_data.py` — изоляция wave41 (0 пересечений: val, protected, старый train),
  инвентаризация пар с 2+ эталонами (val 3, g3 12) (`evidence/data_isolation56.json`).
- `out/lab56/diag56_wu.py` — диагностика видимости синтетических ошибок через wu по типам
  (`evidence/wu_visibility56.json`).
- `out/lab56/search56.py` — сетка 24 конфигураций на val/g3/wave41, гейты G1–G4 (основное и строгое
  прочтение), crit_f1, improves_w41, отличия от rule53 (`evidence/grid_open56.json`).
- `out/lab56/diag56_landing.py` — куда попадают расширения рычага 2 и добавленные добором спаны/токены,
  в т.ч. по типам ошибок на wave41 (`evidence/landing56.json`).
- `out/lab56/folds56.py` — D1-фолды sklearn `GroupKFold(5)` по `str(min(doc_ids))`
  (`evidence/folds56.json`); санити: у чемпиона D1 = 3/5.

## 3. Замер

Не выполнялся: по плану §8 победителя, отличающегося от rule53 и прошедшего реальные гейты G1–G5, нет —
честный отрицательный без замера. Счётчик замеров отложенной части остаётся 14 (раскрыты в README §8);
`tools/rule53.py` — действующая поставка, её `once` в волне 56 не вызывался.
