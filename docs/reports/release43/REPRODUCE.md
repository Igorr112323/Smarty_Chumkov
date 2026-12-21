# Серия 43. Воспроизведение

Волна 43 — **отрицательная**; новый инструмент не создавался (`tools/rule43.py` отсутствует), `tools/rule42b.py`
не менялся, отложенная часть 351 не открывалась. Ниже — как пересчитать все числа отчёта.

## Окружение

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install -q numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0 pyyaml pytest
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

Закреплённые версии: numpy 1.26.4, scipy 1.14.1, scikit-learn 1.5.2.

## Данные и пакет

```sh
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild
```

Ожидается `all_pass: true` (`train.jsonl` SHA-256 `9d435b3a…fa00a`, `val.jsonl` `d2f1bccd…016e6`) и
`spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`. `spanver/`, веса, `package.sha256`,
`docs/protocol.md`, `data/` не менялись.

## Открытые срезы (база и 42b)

```sh
/tmp/venv_pin/bin/python -m tools.rule42b dry --out out/rule42b
```

Пишет `out/rule42b_open.json` (копия в этом отчёте — `evidence/open_baselines_42b.json`). Ожидаемые строки
(база / вето 42 / 42b):

- val: покрытие 0,5932 (35/34/14) / 0,6168 (33/25/16) / 0,6168; строгий IoU 0,4915 / 0,5047 / 0,5047;
  токены 0,5957/0,2981 / 0,6101/0,2415 / 0,6343/0,2415; ответы 0,6667/0,2885 / 0,6990/0,2019 / 0,6990/0,2019.
- gold_v3 551: покрытие 0,5000 (143/216/70) / 0,5138 (140/192/73) / 0,5248 (143/189/70); 1:1 0,4868 / 0,5000 /
  0,5111; строгий 0,4374 / 0,4481 / 0,4556; токены 0,5573/0,3770 / 0,5633/0,3537 / 0,5838/0,3579; ответы
  0,6533/0,3961 / 0,6780/0,3287 / 0,6780/0,3287.

## Лаборатория волны 43 (`out/lab43/`, git-игнорируется)

Скрипты требуют `sys.path` на `out/lab43` и корень репозитория; запускать из корня:

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab43/build43.py            # кэш строк cache_val.jsonl / cache_g3.jsonl (продукт + wu + признаки)
$PY out/lab43/lever1a.py            # сетка вето (полный срез), ранний прогон фолдов
$PY out/lab43/lever1a_folds.py      # фолды вето (вариант с локальной базой и с полносрезной)
$PY out/lab43/lever1b.py            # сетка «добавить» (24 правила)
$PY out/lab43/lever2.py             # сетка мульти-фрагментов (54 конфигурации)
$PY out/lab43/combined.py           # объединённая сетка 27 (veto×add×multi, whole 0,86)
$PY out/lab43/eval_candidates.py    # 34 кандидата + фолдовые дельты условия (б)
$PY out/lab43/exact_scan43.py       # точная ссылка 42b + скан 135 конфигураций → cands_exact.json
$PY out/lab43/select43.py           # отбор по цели «частичные эталоны g3», фолдовые выборы
$PY out/lab43/final_select.py       # сетка вето по полному правилу, критерий запаса ansFPR
$PY out/lab43/fold_check43.py       # чистая фолдовая проверка порогов (g3, локальная база фолда)
$PY out/lab43/fold_stability43.py   # фолдовая устойчивость параметров кандидата
$PY out/lab43/wide_search.py        # расширенный поиск 1425 конфигураций
$PY out/lab43/build_diag43.py       # сборка evidence/diagnostics_open.json
```

`build43.py` должен дать `wu`, совпадающий с `tools.rule42.unsupported_share` (0 расхождений на 150+551), а
`lever2.py`/`exact_scan43.py` — открытые числа 42b, совпадающие с `tools.rule42b dry` до 4 знаков.

## Ожидаемые ключевые числа (`evidence/diagnostics_open.json`)

- `win: false`; `held_not_measured: true`; `held_previous_measurements` — три записи (серии 40, 42, 42b).
- `lever1a`: `feasible` = [0,08; 0,09; 0,10]; `chosen_full.t` = 0,09; `fold_picks_wu_only` =
  [0,08; 0,09; 0,23; 0,09; 0,15]; `fold_common_argmax` = [] → не устойчив.
- `lever1b`: 24 правила, 12 проходят ограничения; правило «все числа отсутствуют, whole» — 4 пары g3 / 0 val;
  ни одно не даёт «не хуже 42b».
- `lever2`: 54 конфигурации, 8 проходят ограничения, все `k=3, num`, все хуже 42b.
- `combined`: 27 конфигураций; `cond_a_true` 18; `all_ok` 18; лишь одна не хуже 42b — сама 42b.
- `grid_exact_42b`: 135 конфигураций; `pass_a` 85; `not_worse_than_42b` 1 (veto 0,08, whole 0,86, без add/multi);
  `pass_all` 1.
- `wide_search`: 1425 конфигураций; `n_constraints_ok` 832; `wins_vs_base` 177; `n_not_worse_42b` 1;
  `pass_vs_42b` 0.
- `final_selection`: кандидат `{veto_t: 0,09, whole_t: 0,86, add: {frac: 1,0, min_nums: 1, span: "whole"},
  multi_k: null}`; g3 покрытие 0,5238 (143/190/70), токены 0,5795/0,3640, ответы 0,6765/0,3315; val — как 42b;
  `not_worse_than_42b_g3: false`, `not_worse_than_42b_val: true`; `fold_family_picks.veto_only` =
  [0,08; 0,09; 0,23; 0,09; 0,15], `.full_rule` = [0,21; 0,23; 0,23; 0,21; 0,21]; `fold_stable` — false/false.
- `partial_gold`: g3 62 пары / 80 эталонов; база покрытие 0,637037 (43/12/37), 42b 0,651852 (44/11/36),
  кандидат 0,671533 (46/11/34); val 23 пары / 26 эталонов, база = 42b = кандидат 0,666667 (15/4/11);
  `fold_deltas_vs_base.candidate` = [0; 0,042339; 0,091667; 0; 0,055556], `.r42b` = [0; 0; 0; 0; 0,055556].

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py tests/test_ranker.py -q
git status --short   # новые файлы серии 43: только docs/reports/release43/
sha256sum docs/reports/release43/evidence/*.json
```

Ожидается 21 passed; `tools/rule42b.py` и `tools/rule42.py` без изменений.
