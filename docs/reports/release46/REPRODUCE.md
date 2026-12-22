# Серия 46. Воспроизведение

Волна 46: новый инструмент `tools/rule46.py` (композитный счёт предложения `score = wu − a·[чужое
число] − b·[отрицание] − c·[усилитель]` только для ранжирования кандидатов внутри помеченной пары;
гейт и сторона «добавить» — 43b). На открытых срезах выбрана конфигурация `t_veto = 0,14`,
`t_loc = 0,805`, `max_spans = 1`, `nonov`, `a = 0,10, b = 0, c = 0`; она координатно отличается от
`tools/rule44.py` на 2 парах (`val sber000296`, `g3 rusci000260`). Отложенная часть 351 измерена
**один раз** (седьмое измерение по счёту; все предыдущие раскрыты в `README.md`). `tools/rule42.py`,
`tools/rule42b.py`, `tools/rule43b.py`, `tools/rule44.py`, `tools/rule45.py`, `spanver/`, веса,
`package.sha256`, `docs/protocol.md`, `data/` не менялись.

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

## Открытые срезы (база, 42b, 43b, 44, 46)

```sh
/tmp/venv_pin/bin/python -m tools.rule46 open --out out/rule46
```

Пишет `out/rule46_open.json` (копия в отчёте — `evidence/open_baselines_46.json`). Строки 46:

- val 150: покрытие 0,6408 (33/21/16), 1:1 0,6408, строгий IoU 0,5243 (27/27/22), токены
  0,6540/0,2090 (1088/720/431/2725), ответы 0,7216/0,1538 (35/16/11/88); кандидаты 0,3538/0,0171;
- gold_v3 551: покрытие 0,5410 (145/178/68), 1:1 0,5273, строгий IoU 0,4595 (122/196/91), токены
  0,5829/0,3662 (5093/4884/2405/8454), ответы 0,6695/0,3230 (156/115/39/241); кандидаты 0,3363/0,0266;
- база 0.2.3: val 0,5932 (35/34/14) / 0,5957/0,2981 / 0,6667/0,2885; g3 0,5000 (143/216/70) /
  0,5573/0,3770 / 0,6533/0,3961;
- 42b и 43b — как в `docs/reports/release44/REPRODUCE.md`; 44 на открытых срезах — как в
  `docs/reports/release45/REPRODUCE.md` (val 0,6346 / g3 0,5400).

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule46 once --out out/rule46
```

Пишет `out/rule46_once.json` (копия — `evidence/rule46_once.json`), только счётчики. Ожидается (строки
46 совпадают со строками 44):

- база: покрытие 0,3950 (95/138/153), 1:1 0,3254, строгий 0,2386, токены 0,4166/0,3547
  (2536/3513/3590/6392), ответы 0,6163/0,4541 (106/94/38/113);
- 42b: покрытие 0,4359 (102/118/146), токены 0,4460/0,3722, ответы 0,6306/0,4058;
- 43b: покрытие 0,4367 (100/110/148), токены 0,4522/0,3754, ответы 0,6316/0,3720;
- **46**: покрытие 0,4515 (107/119/141), 1:1 0,3797 (86/119/162), строгий 0,2781 (63/142/185), токены
  0,4663/0,3811 (3010/3775/3116/6130), ответы 0,6316/0,3720 (102/77/42/130); кандидаты
  0,1590/0,0285 (57/179/485/4025); вердикт: «Ответы» закрыты, «Фрагменты» и «Токены» — нет,
  закрывающая строка не пишется.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 46: tools/rule46.py, tests/test_rule46.py, docs/reports/release46/
sha256sum docs/reports/release46/evidence/*.json
```

Ожидается 49 passed (9 из них — `tests/test_rule46.py`); `tools/rule42.py`, `tools/rule42b.py`,
`tools/rule43b.py`, `tools/rule44.py`, `tools/rule45.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab46/`, git-игнорируется)

Скрипты требуют `sys.path` на `out/lab46` и корень репозитория; запускать из корня. Порядок:

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab46/build46.py           # кэш строк cache_val.jsonl / cache_g3.jsonl (продукт + wu + предложения)
$PY out/lab46/check_base46.py      # база 0.2.3: val 0,5932, g3 0,5000; 44 fast == ref
$PY out/lab46/folds46.py           # GroupKFold(5) doc-изоляция; partial 62 пары, multi 12
$PY out/lab46/grid46.py            # сетка t_veto x t_loc (893 -> 173) -> grid46.json
$PY out/lab46/probe_comp.py        # частота срабатывания штрафов
$PY out/lab46/grid46_comp.py       # координатный спуск (a,b,c) по полной сетке -> grid46_comp.json
$PY out/lab46/probe_best.py        # сравнение с 44, max_spans 2–3 по фолдам
$PY out/lab46/fn_diag.py           # FN-диагностика -> fn_diag.json
$PY out/lab46/fine_comp.py         # выбранная точка, D1, partial-фолды, отличия от 44 -> fine_comp.json
$PY out/lab46/build_diag46.py      # сборка evidence/diagnostics_open.json (до замера отложенной части)
```

Ключевые ожидаемые числа: сетка 893 → 173 проходят ограничения (только `t_veto` 0,14…0,21), лучшая
чистая точка = 44 (`t_veto = 0,14, t_loc = 0,805`) с критерием +0,040037; композит `a = 0,10, b = 0,
c = 0` с той же точкой — критерий +0,041045, `gm9` +0,033828; 2 координатных отличия от 44; дельта
подвыборки частичных эталонов +0,062264, фолды `[0; 0,001898; 0,091667; 0,046798; 0,153846]`; `max_spans`
2–3 — фолд 0 отрицателен (−0,024615), отклонено.

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab46/{grid46,grid46_comp,fine_comp}.json` и
  пересчёта выбранной точки до замера отложенной части (`held_not_measured: true`).
- `out/rule46_once.json` копируется в `evidence/` после `once`. Волна 46 — 7-е измерение отложенной
  части; все шесть предыдущих перечислены в `diagnostics_open.json` (`held_previous_measurements`) и
  в `README.md`.
