# Серия 48. Воспроизведение

Волна 48: новый инструмент `tools/rule48.py` — вето точности спанов `t_span = 0,30` в ветви точечной
локализации поверх правила rule47 (`t_veto = 0,14`, `t_whole = 0,82`, `p_thresh = 0,70`, композитная
локализация `score = wu − 0,10·[чужое число]`, `max_spans = 1`, `t_loc = 0,805`, `t_low = None`,
`pad = 0`; гейт и сторона «добавить» — 43b). Вето спанов не затрагивает ветвь расширения «весь ответ».
Выбранная конфигурация координатно отличается от rule47 на 31 паре открытых срезов (3 val + 28 g3),
поэтому отложенная часть 351 измерена **один раз** (девятое измерение; все предыдущие раскрыты в
`README.md`). `tools/rule42.py`, `rule42b.py`, `rule43b.py`, `rule44.py`, `rule45.py`, `rule46.py`,
`rule47.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не менялись.

## Окружение

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install -q numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0 pyyaml pytest
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

## Данные и пакет

```sh
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild
```

Ожидается `all_pass: true` (`train.jsonl` SHA-256 `9d435b3a…fa00a`, `val.jsonl` `d2f1bccd…016e6`) и
`spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`.

## Открытые срезы (база, 42b, 43b, 44, 46, 47, 48)

```sh
/tmp/venv_pin/bin/python -m tools.rule48 open --out out/rule48
```

Пишет `out/rule48_open.json` (копия — `evidence/open_baselines_48.json`). Строки 48:

- val 150: покрытие 0,6400 (32/19/17), токены 0,6343/0,2284 (1071/787/448/2658), ответы 0,7021/0,1442
  (33/15/13/89); справочно 1:1 0,6263 (31/19/18), строгий IoU 0,4646 (23/27/26);
- gold_v3 551: покрытие 0,5726 (136/126/77), токены 0,5961/0,3477 (5153/4638/2345/8700), ответы
  0,6561/0,2865 (145/102/50/254); справочно 1:1 0,5574 (131/126/82), строгий IoU 0,4723 (111/146/102);
- база 0.2.3: val 0,5932 (35/34/14) / 0,5957/0,2981 / 0,6667/0,2885; g3 0,5000 (143/216/70) /
  0,5573/0,3770 / 0,6533/0,3961;
- rule47: val 0,6602 (34/20/15) / 0,6453/0,2331 / 0,7216/0,1538; g3 0,5468 (146/175/67) / 0,5955/0,3737 /
  0,6695/0,3230.

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule48 once --out out/rule48
```

Пишет `out/rule48_once.json` (копия — `evidence/rule48_once.json`), только счётчики. Ожидается:

- база: покрытие 0,3950 (95/138/153), токены 0,4166/0,3547 (2536/3513/3590/6392), ответы 0,6163/0,4541
  (106/94/38/113);
- rule47: покрытие 0,4731 (110/107/138), токены 0,4826/0,3962 (3196/3924/2930/5981), ответы 0,6316/0,3720
  (102/77/42/130);
- **48**: покрытие **0,4756 (107/95/141)**, токены **0,4848/0,3756** (3150/3720/2976/6185), ответы
  **0,6472/0,3140** (100/65/44/142); справочно 1:1 0,3859 (82/95/166), строгий IoU 0,2729 (58/119/190);
  кандидаты 0,1541/0,0253; вердикт: «Ответы» закрыты, «Фрагменты» (0,4756 < 0,50) и «Токены»
  (F1 0,4848 < 0,50) — нет; закрывающая строка не пишется.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 48: tools/rule48.py, tests/test_rule48.py, docs/reports/release48/
sha256sum docs/reports/release48/evidence/*.json
```

Ожидается 68 passed (11 из них — `tests/test_rule48.py`); `tools/rule42.py`, `rule42b.py`, `rule43b.py`,
`rule44.py`, `rule45.py`, `rule46.py`, `rule47.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab48/`, git-игнорируется)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab48/build48.py         # кэш продукта + признаки предложений/клауз -> cache_val.jsonl / cache_g3.jsonl
$PY out/lab48/verify_lib.py      # 0 отличий от tools.rule47.py на 701 паре (точность лаборатории)
$PY out/lab48/search48.py        # этапы R1–R6 и P (1080 конфигураций P) -> search48_RP.json, all_feas_RP.json
$PY out/lab48/reselect48.py      # пересчёт R4 под пререгистрированным «И», этап C (486), выбор -> selection48.json
$PY out/lab48/folds48.py         # отличие от rule47 (31 пара) и D1 по doc-изолированным фолдам -> folds48.json
$PY out/lab48/build_diag48.py    # сборка evidence/diagnostics_open.json (до замера отложенной части)
```

Ключевые ожидаемые числа: `verify_lib.py` — 0 отличий от rule47 на 701 паре; этапы R (R1 5 проходят,
лучший 0,015206; R2/R3/R5/R6 — только база 0,046816); R4 под «И» — из 234 конфигураций правилом связки исключено 221; из 13 оставшихся рассмотрено 12 вариантов вето (13-й — «вето нет» = база), проходят все 12, лучший 0,046816 (= база),
прочтение «замена гейта» — 0 проходят; P — 1080 конфигураций, 91 проходят, лучший `t_span = 0,30,
narrow = None, t_loc = 0,805`, crit 0,072632, gm8 0,052272; этап C — 486 конфигураций, 346 проходят,
лучший тот же (ничья с `c = 0,05` решается простотой); отличие от rule47 — 31 пара (3 val + 28 g3);
D1 — 3/5 (фолд 1: ответы F1, фолд 4: токены FPR и ответы F1). Раскрытие отклонения лаборатории
(независимое «ИЛИ»-вето, `second_veto = ('numbers', 0,5, 2)`, crit 0,092902) — в
`evidence/diagnostics_open.json` (`R4_exploratory_OR_deviation`), не выбрано.

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab48/{search48_RP,all_feas_RP,search48_C,selection48,folds48}.json`
  (`held_not_measured: true`); `out/rule48_once.json` копируется в `evidence/` после `once`.
- Волна 48 — 9-е измерение отложенной части; все восемь предыдущих перечислены в
  `diagnostics_open.json` (`held_previous_measurements`) и в `README.md`.
- Пререгистрация `plan.md` не переписывалась; отклонение лаборатории (реализация R4 как «ИЛИ») и
  пересчёт под пререгистрированным «И» раскрыты в `README.md` §2 и `diagnostics_open.json`.
