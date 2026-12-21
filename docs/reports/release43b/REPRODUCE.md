# Серия 43b. Воспроизведение

Волна 43b: новый инструмент `tools/rule43b.py` (вето `wu<0,14`, `wu≥0,84`→весь ответ, сторона
«добавить» — все числа ответа отсутствуют в документе), отложенная часть 351 измерена **один раз**
(четвёртое измерение по счёту; предыдущие три раскрыты в `README.md`). `tools/rule42.py` и
`tools/rule42b.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не менялись.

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

## Открытые срезы (база, 42b, 43b)

```sh
/tmp/venv_pin/bin/python -m tools.rule43b dry --out out/rule43b
```

Пишет `out/rule43b_open.json` (копия в отчёте — `evidence/open_baselines_43b.json`). Ожидаемые строки
(база / 42b / 43b):

- val: покрытие 0,5932 (35/34/14) / 0,6168 (33/25/16) / 0,6337 (32/20/17); 1:1 0,5932 / 0,6168 / 0,6337;
  строгий IoU 0,4915 / 0,5047 / 0,5149; токены 0,5957/0,2981 / 0,6343/0,2415 / 0,6520/0,2084 (43b
  1082/718/437/2727); ответы 0,6667/0,2885 / 0,6990/0,2019 / 0,7216/0,1538 (43b 35/16/11/88).
- gold_v3 551: покрытие 0,5000 (143/216/70) / 0,5248 (143/189/70) / 0,5351 (141/173/72); 1:1 0,4868 /
  0,5111 / 0,5211; строгий IoU 0,4374 / 0,4556 / 0,4559; токены 0,5573/0,3770 / 0,5838/0,3579 /
  0,5794/0,3614 (43b 5024/4821/2474/8517); ответы 0,6533/0,3961 / 0,6780/0,3287 / 0,6695/0,3230 (43b
  156/115/39/241).

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule43b once --out out/rule43b
```

Пишет `out/rule43b_once.json` (копия — `evidence/rule43b_once.json`), только счётчики. Ожидается:

- база: покрытие 0,3950 (95/138/153), 1:1 0,3254, строгий 0,2386, токены 0,4166/0,3547
  (2536/3513/3590/6392), ответы 0,6163/0,4541 (106/94/38/113);
- 42b: покрытие 0,4359 (102/118/146), 1:1 0,3624, строгий 0,2595, токены 0,4460/0,3722
  (2816/3687/3310/6218), ответы 0,6306/0,4058 (105/84/39/123);
- 43b: покрытие 0,4367 (100/110/148), 1:1 0,3616 (79/110/169), строгий 0,2563 (56/133/192), токены
  0,4522/0,3754 (2876/3718/3250/6187), ответы 0,6316/0,3720 (102/77/42/130);
  вердикт: строка «Ответы» закрыта (F1 ≥ 0,50 и FPR ≤ 0,40), «Фрагменты» и «Токены» — нет.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 43b: tools/rule43b.py, tests/test_rule43b.py, docs/reports/release43b/
sha256sum docs/reports/release43b/evidence/*.json
```

Ожидается 23 passed (7 из них — `tests/test_rule43b.py`); `tools/rule42.py`, `tools/rule42b.py`,
`spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab43/`, git-игнорируется)

Скрипты требуют `sys.path` на `out/lab43` и корень репозитория; запускать из корня. Порядок:

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab43/build43.py            # кэш строк cache_val.jsonl / cache_g3.jsonl (продукт + wu + признаки)
$PY out/lab43/grid43b.py            # сетка 774 (whole 0.80..0.90), ограничения и условие (б)
$PY out/lab43/diag_fold43b2.py      # пересечение D1/D2/D3 на грубой сетке (D1 222, D2 69, D3 0)
$PY out/lab43/frontier43b.py        # тонкая сетка 1440 (veto .08-.25 x whole .74-.93 x 4 add): 743 проходят ограничения
$PY out/lab43/fold_fine43b.py       # D1/D2 на тонкой сетке: D1 458, D2 181, D1&D2 0
$PY out/lab43/funnel43b.py          # воронка: 1440 → 743 → 508 → 422 → 312
$PY out/lab43/rechoose43b.py        # финальный выбор на тонкой D1: veto 0.14, whole 0.84, add nums/1.0/1/whole
$PY out/lab43/chosen43b.py          # полные счётчики и фолдовая детализация выбранной конфигурации
$PY out/lab43/build_diag43b.py      # сборка evidence/diagnostics_open.json
```

Ключевые ожидаемые числа: воронка `grid 1440 → constraints 743 → (б) 508 → D1 422 → ответы лучше 42b
на обоих срезах 312`; выбранная конфигурация `{veto_t: 0,14, whole_t: 0,84, add: {kind: nums, frac: 1,0,
min_nums: 1, span: whole}, multi_k: null}` с минимальным запасом +0,035104 (аргмин `g_cov`); частичные
эталоны g3 0,671533 (46/11/34) против базы 0,637037 (43/12/37) и 42b 0,651852 (44/11/36), дельты по
фолдам [0; 0,042339; 0,091667; 0; 0,055556]; изменения флагов против 42b: g3 −4 чистых/−6 нечистых,
+2/+2; val −5/−1, +0/+0.

`build43.py` должен дать `wu`, совпадающий с `tools.rule42.unsupported_share` (0 расхождений на
150+551), а `grid43b.py`/`frontier43b.py` — открытые числа 42b, совпадающие с `tools.rule42b dry` до
4 знаков; `tools.rule43b dry` должен совпасть с выбранной конфигурацией лаборатории до знака.
(В `rechoose43b.py` тай-брейк сортирует полный вектор из 10 запасов по возрастанию и лишь затем пороги —
именно поэтому выбирается `0,14`, а не `0,13` с тем же минимумом.)

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab43/{funnel43b,rechoose43b,chosen43b,grid43b}.json`
  и `out/rule43b_open.json`; `out/rule43b_once.json` копируется в `evidence/` вручную после `once`.
- В `diagnostics_open.json` поля `held_measured_once: true`, `held_measurement.rows_closed: ["answers"]`,
  `rows_open: ["fragments", "tokens"]`, `closing_line_written: false`.
