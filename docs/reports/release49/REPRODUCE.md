# Серия 49. Воспроизведение

Волна 49: новый инструмент `tools/rule49.py` — независимое второе вето («ИЛИ») с порогом `t1 = 0,08`
и жёстким числовым условием (`numbers(frac = 0,5; min_absent = 2)`), поверх правила rule48, но без
вето спанов (`t_span = None`). Гейт и сторона «добавить» — 43b; расширение «весь ответ» по
`wu ≥ 0,82` ИЛИ `pshare ≥ 0,70`; композитная локализация предложений (`score = wu − 0,10·[чужое
число]`, `max_spans = 1`, `t_loc = 0,805`, `pad = 0`). Выбранная конфигурация координатно отличается
от rule48 на 58 парах открытых срезов (13 val + 45 g3), поэтому отложенная часть 351 измерена **один
раз** (десятое измерение; все предыдущие раскрыты в `README.md`). `tools/rule42.py`, `rule42b.py`,
`rule43b.py`, `rule44.py`, `rule45.py`, `rule46.py`, `rule47.py`, `rule48.py`, `spanver/`, веса,
`package.sha256`, `docs/protocol.md`, `data/` не менялись.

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

## Открытые срезы (база, 42b, 43b, 44, 46, 47, 48, 49)

```sh
/tmp/venv_pin/bin/python -m tools.rule49 open --out out/rule49
```

Пишет `out/rule49_open.json` (копия — `evidence/open_baselines_49.json`). Строки 49:

- val 150: покрытие 0,6476 (34/22/15), токены 0,6236/0,2522 (1082/869/437/2576), ответы 0,7071/0,1731
  (35/18/11/86); справочно 1:1 0,6346 (33/22/16), строгий IoU 0,4808 (25/30/24);
- gold_v3 551: покрытие 0,6029 (148/130/65), токены 0,6073/0,3561 (5341/4749/2157/8589), ответы
  0,6753/0,3118 (156/111/39/245); справочно 1:1 0,5885 (143/130/70), строгий IoU 0,5062 (123/150/90);
- база 0.2.3: val 0,5932 (35/34/14) / 0,5957/0,2981 / 0,6667/0,2885; g3 0,5000 (143/216/70) /
  0,5573/0,3770 / 0,6533/0,3961;
- rule48: val 0,6400 (32/19/17) / 0,6343/0,2284 / 0,7021/0,1442; g3 0,5726 (136/126/77) /
  0,5961/0,3477 / 0,6561/0,2865.

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule49 once --out out/rule49
```

Пишет `out/rule49_once.json` (копия — `evidence/rule49_once.json`), только счётчики. Ожидается:

- база: покрытие 0,3950 (95/138/153), токены 0,4166/0,3547 (2536/3513/3590/6392), ответы 0,6163/0,4541
  (106/94/38/113);
- rule48: покрытие 0,4756 (107/95/141), токены 0,4848/0,3756 (3150/3720/2976/6185), ответы 0,6472/0,3140
  (100/65/44/142);
- **49**: покрытие **0,4701 (110/110/138)**, токены **0,4833/0,3937** (3195/3900/2931/6005), ответы
  **0,6177/0,3961** (101/82/43/125); справочно 1:1 0,3874 (86/110/162), строгий IoU 0,2793 (62/134/186);
  кандидаты 0,1609/0,0292; вердикт: «Ответы» закрыты (на границе), «Фрагменты» (0,4701 < 0,50) и
  «Токены» (F1 0,4833 < 0,50) — нет; закрывающая строка не пишется. На отложенной части результат
  **хуже rule48** по покрытию, токенам F1, ответам F1/FPR и токенам FPR — гипотеза не подтвердилась.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule49.py tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 49: tools/rule49.py, tests/test_rule49.py, docs/reports/release49/
sha256sum docs/reports/release49/evidence/*.json
```

Ожидается 78 passed (10 из них — `tests/test_rule49.py`); `tools/rule42.py`, `rule42b.py`, `rule43b.py`,
`rule44.py`, `rule45.py`, `rule46.py`, `rule47.py`, `rule48.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab49/`, git-игнорируется)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab49/verify49.py            # 0 отличий от tools.rule48.py на 701 паре (база волны 49)
$PY out/lab49/search49.py            # рычаг A (ОБЕ семантики, 1170), фолды A, рычаг B -> search49.json
$PY out/lab49/final49.py             # чистая сетка B (495), выбор, D1, отличия -> final49.json
$PY out/lab49/fold_d1_scan.py        # D1-скан по A (1170) и B (495) -> fold_d1_scan.json
$PY out/lab49/selection_final.py     # финальный выбор по §5, D1 выбранного/альтернативы, обе семантики -> selection49.json
$PY out/lab49/folds49.py             # фолды по полной сетке A (пересечение) -> folds49.json
$PY out/lab49/build_diag49.py        # сборка evidence/diagnostics_open.json (до замера отложенной части)
```

Ключевые ожидаемые числа: `verify49.py` — 0 отличий от rule48 на 701 паре; рычаг A «ИЛИ» — 1170
конфигураций, проходят 174, лучший `t1 = 0,08`, `numbers(0,5; 2)`, `t_span = None`, crit 0,102851,
gm8 0,043950; «И» (с активным вторым вето) — 147 проходят, лучший crit 0,077869; «И» по всей сетке —
0,080376; лучшее с активным `t_span` — `t_span = 0,35`, crit 0,088745, gm8 0,070640; рычаг B — 495
конфигураций, 198 проходят, `narrow != None` нигде не лучше; фолды A — размеры множеств 511/250/238/418/92,
пересечение пусто; D1 5/5 — 0 конфигураций, 4/5 — 12 (без второго вето), выбранная — 3/5 (фолд 2:
ansF1 −0,0046; фолд 4: tokFPR +0,0167, ansF1 −0,0018); отличие от rule48 — 58 пар (13 val + 45 g3).

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab49/{search49,selection49,final49,folds49,fold_d1_scan,sensitivity49}.json`
  (`held_not_measured: true`); `out/rule49_once.json` копируется в `evidence/` после `once`.
- Волна 49 — 10-е измерение отложенной части; все девять предыдущих перечислены в
  `diagnostics_open.json` (`held_previous_measurements`) и в `README.md`.
- Пререгистрация `plan.md` не переписывалась. Отклонение лаборатории волны 48 (реализация R4 как
  «ИЛИ») раскрыто в `docs/reports/release48/`; в этой волне «ИЛИ» — заранее объявленная гипотеза.
