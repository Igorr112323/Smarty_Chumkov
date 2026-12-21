# Серия 44. Воспроизведение

Волна 44: новый инструмент `tools/rule44.py` (предложенческая локализация `wu`: вариант `nonov`,
`max_spans = 1`, `t_loc = 0,805`, `t_add = None`; база гейта — 43b: вето `wu < 0,14`, `wu ≥ 0,84` → весь
ответ, сторона «добавить» — все числа ответа отсутствуют в документе). Отложенная часть 351 измерена
**один раз** (пятое измерение по счёту; все предыдущие раскрыты в `README.md`). `tools/rule42.py`,
`tools/rule42b.py`, `tools/rule43b.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/`
не менялись.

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
`spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`.

## Открытые срезы (база, 42b, 43b, 44)

```sh
/tmp/venv_pin/bin/python -m tools.rule44 dry --out out/rule44
```

Пишет `out/rule44_open.json` (копия в отчёте — `evidence/open_baselines_44.json`). Ожидаемые строки
(база / 42b / 43b / 44):

- val: покрытие 0,5932 (35/34/14) / 0,6168 (33/25/16) / 0,6337 (32/20/17) / 0,6346 (33/22/16); 1:1
  0,5932 / 0,6168 / 0,6337 / 0,6346; строгий IoU 0,4915 / 0,5047 / 0,5149 / 0,5192; токены 0,5957/0,2981 /
  0,6343/0,2415 / 0,6520/0,2084 / 0,6503/0,2145 (44: 1088/739/431/2706); ответы 0,6667/0,2885 /
  0,6990/0,2019 / 0,7216/0,1538 / 0,7216/0,1538 (44: 35/16/11/88).
- gold_v3 551: покрытие 0,5000 (143/216/70) / 0,5248 (143/189/70) / 0,5351 (141/173/72) / 0,5400
  (145/179/68); 1:1 0,4868 / 0,5111 / 0,5211 / 0,5263; строгий IoU 0,4374 / 0,4556 / 0,4559 / 0,4586;
  токены 0,5573/0,3770 / 0,5838/0,3579 / 0,5794/0,3614 / 0,5823/0,3674 (44: 5093/4901/2405/8437);
  ответы 0,6533/0,3961 / 0,6780/0,3287 / 0,6695/0,3230 / 0,6695/0,3230 (44: 156/115/39/241).

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule44 once --out out/rule44
```

Пишет `out/rule44_once.json` (копия — `evidence/rule44_once.json`), только счётчики. Ожидается:

- база: покрытие 0,3950 (95/138/153), 1:1 0,3254, строгий 0,2386, токены 0,4166/0,3547
  (2536/3513/3590/6392), ответы 0,6163/0,4541 (106/94/38/113);
- 43b: покрытие 0,4367 (100/110/148), 1:1 0,3616 (79/110/169), строгий 0,2563 (56/133/192), токены
  0,4522/0,3754 (2876/3718/3250/6187), ответы 0,6316/0,3720 (102/77/42/130);
- **44**: покрытие 0,4515 (107/119/141), 1:1 0,3797 (86/119/162), строгий 0,2781 (63/142/185), токены
  0,4663/0,3811 (3010/3775/3116/6130), ответы 0,6316/0,3720 (102/77/42/130); вердикт: строка «Ответы»
  остаётся закрытой (F1 ≥ 0,50 и FPR ≤ 0,40), «Фрагменты» и «Токены» — нет, закрывающая строка не
  пишется.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 44: tools/rule44.py, tests/test_rule44.py, docs/reports/release44/
sha256sum docs/reports/release44/evidence/*.json
```

Ожидается 31 passed (8 из них — `tests/test_rule44.py`); `tools/rule42.py`, `tools/rule42b.py`,
`tools/rule43b.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab44/`, git-игнорируется)

Скрипты требуют `sys.path` на `out/lab44` и корень репозитория; запускать из корня. Порядок:

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab44/build44.py            # кэш строк cache_val.jsonl / cache_g3.jsonl (продукт + wu + предложения)
$PY out/lab44/grid44.py             # первая сетка 130 (база 43b + литеральная replace) — 9 допустимых
$PY out/lab44/grid44b.py            # широкая сетка 960: варианты replace/union/nonov/intersect/multionly
$PY out/lab44/fold44.py             # фолды GroupKFold(5), doc-изоляция; частичные эталоны, 2+ эталона
$PY out/lab44/fold44b.py            # фолды на широкой сетке
$PY out/lab44/grid44c.py            # тонкая сетка: 5 вариантов x 3 max_spans x 82 t_loc x 5 t_add = 6150; 1579 допустимых
$PY out/lab44/final44.py            # проверка (б)+(в) у топа, выбор: nonov ms=1 t_loc=0.805 ta=None, запас +0.040037
$PY out/lab44/explore44c.py         # отклонённые чтения extend / drop_supported
$PY out/lab44/build_diag44.py       # сборка evidence/diagnostics_open.json
```

Ключевые ожидаемые числа: тонкая сетка 6150 → 1579 допустимых; топ-600: (б) 600/600, (б)+(в) 192/600;
выбранная конфигурация `{variant: nonov, max_spans: 1, t_loc: 0.805, t_add: null}` с мин. запасом
+0,040037 (аргмин `g_cov`), вектор запасов [0,040037; 0,082323; 0,134615; 0,150329]; (б) частичные
эталоны 0,699301 против базы 0,637037, дельты [0; 0,001898; 0,091667; 0,046798; 0,153846]; (в) 2+
эталона 0,693878 против базы 0,638298, дельты [0; 0; 0; 0; 0,136223]; D1 — 5/5.

`build44.py` должен дать `wu`, совпадающий с `tools.rule42.unsupported_share` (0 расхождений на 150+551),
а `grid44.py`/`grid44b.py` — открытые числа базы/42b/43b, совпадающие с `tools.rule43b dry` до 4 знаков;
`tools.rule44 dry` должен совпасть с выбранной конфигурацией лаборатории до знака (g3 покрытие 0,540037,
val покрытие 0,634615).

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab44/{grid44,grid44b,grid44c,final44,fold44b}.json`
  и `out/rule44_open.json`; `out/rule44_once.json` копируется в `evidence/` после `once`.
- В `diagnostics_open.json` поля `chosen`, `grids`, `rejected`, `funnel`, `fold_diagnostic`,
  `open_slices`, `selection_rule`; `held_not_measured: true` — диагностика открытых срезов собрана до
  замера отложенной части (фактические итоги — в `README.md` и `evidence/rule44_once.json`).
