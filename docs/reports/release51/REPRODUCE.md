# Серия 51. Воспроизведение

Волна 51: три прицела по анатомии ошибок поверх правила 48 (щит вето, асимметричное вето, экономия
символов). Итог — **отрицательный: замер отложенной части не требуется, чемпион — правило 48**. Из 96
конфигураций ограничения «строки договора не ниже rule48 на обоих срезах» прошли 4, все
координатно идентичны rule48. Нового инструмента нет (`tools/rule51.py` не создавался — победитель
отбора совпадает с чемпионом), `tools/rule42.py` … `tools/rule50.py`, `spanver/`, веса,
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

Ожидается `all_pass: true` и `spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`.

## Состояние поставки (замеров в волне 51 нет)

Поставка — правило 48; отложенная часть 351 (замер волны 48, 9-е измерение): покрытие **0,4756**
(107/95/141), токены **0,4848 / 0,3756** (3150/3720/2976/6185), ответы **0,6472 / 0,3140**
(100/65/44/142). Свежий прогон чемпиона на открытых срезах (копия — `evidence/diagnostics_open.json`,
секция `champion.counts`): val 0,6400 (32/19/17) / 0,6343/0,2284 (1071/787/448/2658) /
0,7021/0,1442 (33/15/13/89); g3 0,5726 (136/126/77) / 0,5961/0,3477 (5153/4638/2345/8700) /
0,6561/0,2865 (145/102/50/254). Состояние «замеров 51 нет» фиксируется в
`evidence/diagnostics_open.json` (`held_not_measured: true`).

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новое в волне 51: только docs/reports/release51/
```

Ожидается 88 passed; `tools/`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab51/`, git-игнорируется)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab51/build_cache.py   # кэш пар: замороженный продукт + фичи + флаги жёсткого несоответствия
$PY out/lab51/sanity51.py      # чемпион = rule48 (0 отличий на 701 паре) + анатомия на открытых
$PY out/lab51/search51.py      # сетка 96 + 4 диагностики -> search51.json
$PY out/lab51/final51.py       # щит-пары, фолды D1, вердикт -> final51.json
$PY out/lab51/build_diag51.py  # evidence/diagnostics_open.json
```

Ключевые ожидаемые числа: чемпион = rule48, 0 отличий, счётчики как в волнах 48–50; анатомия — FP на
чистых парах 79% (val) / 84% (g3), FN: 8+30 пар «не замечены», 1+8 «сняты вето»; щит `neg` — 8
изменённых пар (3 TP возвращены: sber000456/626/633; 5 FP добавлены), метрики `sh[neg]`: val
0,6476/0,6406/0,2502/0,7071/0,1731, g3 0,5732/0,5979/0,3498/0,6562/0,2921 (критерий 0,073222, D1 2/5);
`t_high = 0,20` — 38 снятых пар, val 0,6465/0,6356/0,2264/0,7097/0,1346, g3 0,5684/0,5924/0,3435/
0,6529/0,2753 (критерий 0,068376); экономия — crit 0,017895 (g3 покрытие 0,5179); D-remover
(полярность волны 49) — crit 0,028736 (val покрытие 0,5287); прошли ограничения 4 из 96 — все
идентичны чемпиону; фолды `GroupKFold(5)` по `min(doc_ids)` g3 (111/110/110/110/110): D1 чемпиона 3/5
(фолды 1, 4), `sh[neg]` 2/5, `th0.20` 2/5.

## Примечания

- Замер отложенной части в волне 51 **не производился** (гейт «лучше rule48» не пройден) —
  двенадцатое измерение не понадобилось; 11 предыдущих перечислены в `README.md` §6.
- Пререгистрация `plan.md` (sha `a1ec9d8a…8eebe70`) не переписывалась; уроки 49 (U1 — диагностика вне
  отбора; U2 — `t_span` активно) соблюдены.
- Роль «щит» (удержание флага) против роли «сниматель» (полярность волны 49) раскрыты в `README.md` §5
  и в `diagnostics_open.json` (`shield_vs_remover`).
