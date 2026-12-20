# Серия 41. Воспроизведение

Все команды выполняются из корня репозитория. Отложенная часть 351 не читается.

## 1. Окружение

Нужны закреплённые версии из `requirements-train-lexical.txt` (numpy 1.26.4,
scipy 1.14.1, scikit-learn 1.5.2, joblib 1.4.2, threadpoolctl 3.5.0). В более
новом sklearn обучение даёт другие веса, поэтому замеры в нём не сравнимы с
замороженными.

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

## 2. Данные разработки

```sh
python3 -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
```

Ожидаемые SHA: `train.jsonl` `9d435b3a…4fa00a`, `val.jsonl` `d2f1bccd…5016e6`.

## 3. Генерация волны

```sh
python3 -m tools.wave41_gen
```

Пишет `out/lab41/wave41_v2_pairs.jsonl`: 1143 пары (900 точечных, 93 чистых,
150 «весь ответ» 13,1 %), 1243 спана, 763 документа, SHA-256
`c9908562f33df50c0d67bde28bbb7c737c94d3d02f83e58897d8943f1b032d7e`,
6 428 963 байт. Генератор детерминирован (seed 41) и читает только
`out/data/train.jsonl` и `out/data/val.jsonl` (последний — только для исключения
документов val из пула).

Первая версия волны (дословные предложения документа) — `out/lab41/gen_wave41.py`
(лабораторный скрипт вне репозитория; её счётчики — `evidence/grid_v1_results.json`).

## 4. Автоматическая сверка (лабораторные скрипты `out/lab41/`)

Скрипты `out/lab41/` в `.gitignore` и в репозиторий не входят; порядок запуска:

1. `python3 out/lab41/eval_open.py` — базовая линия замороженной модели на
   открытых срезах (val, g3, train-all, волна v1).
2. `python3 out/lab41/prep_cv.py` → `cv_data.pkl` — признаки old+aug и фолды по
   документам.
3. `python3 out/lab41/prep_eval.py` → `eval_cache.pkl` — кэш оценки old+val.
4. `python3 out/lab41/prep_v2.py` → `cv_wave2.pkl`, `eval_cache2.pkl`.
5. В закреплённом окружении:
   - `/tmp/venv_pin/bin/python out/lab41/run_grid2.py` → `grid2_results.json`
     (7 конфигураций × 5 фолдов + val);
   - `/tmp/venv_pin/bin/python out/lab41/run_val_select.py` →
     `val_select_results.json` (выбор рабочей точки на val).
6. Сверка: `fit_model` с тегами `old`+`aug` в закреплённом окружении совпадает с
   `spanver/ranker_weights.json` побитово (`candidate` и `pair`).

Проверка паритета лабораторного движка с продуктом: `out/lab41/pipeline.py`,
`out/lab41/engine.py` — 0 расхождений из 150 на val (и 117/117, 438/438 на
маршруте `ranker` для val и g3).

Артефакты счётчиков: `evidence/grid2_results.json`,
`evidence/val_select_results.json`, `evidence/grid_v1_results.json`.
