# Серия 52. Воспроизведение

Волна 52: слияние соседних предсказанных спанов одного ответа поверх правила 48 (M-adjacent по
зазору G и/или суммарной добавке B, M-all «слить все спаны помеченной пары в один», семейство
«щит sh[neg] + слияние»). Итог — **отрицательный: замер отложенной части не требуется, чемпион —
правило 48**. Строго лучше чемпиона по критерию all5 (запас по всем пяти строкам договора 0,50/0,40)
нет ни одной из 61 конфигурации; максимум критерия 0,052272 достигают чемпион и координатно
идентичная ему `adj[G0,off]` (0 слияний, 0 отличий от rule48 на 701 паре), поэтому 12-е измерение
не производилось. Нового инструмента нет (`tools/rule52.py` не создавался), `tools/rule42.py` …
`tools/rule51.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не менялись.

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

## Состояние поставки (замеров в волне 52 нет)

Поставка — правило 48; отложенная часть 351 (замер волны 48, 9-е измерение): покрытие **0,4756**
(107/95/141), токены **0,4848 / 0,3756** (3150/3720/2976/6185), ответы **0,6472 / 0,3140**
(100/65/44/142). Свежий прогон чемпиона на открытых срезах (`evidence/diagnostics_open.json`,
секция `champion.counts`): val 0,6400 (32/19/17) / 0,6343/0,2284 (1071/787/448/2658) /
0,7021/0,1442 (33/15/13/89); g3 0,5726 (136/126/77) / 0,5961/0,3477 (5153/4638/2345/8700) /
0,6561/0,2865 (145/102/50/254). Состояние «замеров 52 нет» фиксируется в
`evidence/diagnostics_open.json` (`held_not_measured: true`).

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новое в волне 52: только docs/reports/release52/
```

Ожидается 88 passed; `tools/`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab52/`, git-игнорируется; кэш фичей — `out/lab51/cache_{val,g3}.jsonl`)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab51/build_cache.py   # кэш пар: замороженный продукт + фичи (если потерян)
$PY out/lab52/sanity52.py      # чемпион = rule48 (0 отличий на 701 паре) + анатомия выхода
$PY out/lab52/search52.py      # сетка 61 + 3 диагностики -> search52.json
$PY out/lab52/final52.py       # попарная анатомия, эффекты, фолды D1, вердикт -> final52.json
$PY out/lab52/build_diag52.py  # evidence/diagnostics_open.json
```

Ключевые ожидаемые числа: чемпион = rule48, 0 отличий; crit52(48) = 0,052272 (g3 токены FPR);
пар с 2+ спанами на выходе чемпиона 10 (val 2 + g3 8), зазоры val [1, 249], g3 [1,1,4,4,78,120,125,
144,203,226], зазоров ≤ 0 нет; ничья ровно `adj[G0,off]` (0 слияний, 0 отличий); строго лучше 0 из 61;
допустимы 25; все 30 sh[neg]-конфигураций вне G2; D1 = 3/5 у всех (фолды 1 и 4); эффекты: adj[G20,off]
val cov 0,6465 / g3 0,5775 (ΔFP −1/−4, g3 tokFPR +0,00015), adj[off,B200] g3 cov 0,5855 (ΔTP +1,
FP −8, FN −1, tokFPR +0,001649), merge-all g3 cov 0,5953 (ΔTP +3, FP −11, FN −3, tokFPR +0,004573);
диагностика: D-premerge 0,033828, D-all-raw 0,021233, D-shield-only 0,050172.

## Примечания

- Замер отложенной части в волне 52 **не производился** (на максимуме критерия нет отличающейся
  конфигурации) — двенадцатое измерение не понадобилось; 11 предыдущих перечислены в `README.md` и в
  `evidence/diagnostics_open.json`.
- Пререгистрация `plan.md` (sha `b207334a…78332`) не переписывалась; уроки 49 (U1 — диагностика вне
  отбора; U2 — `t_span` активно) соблюдены; уточнения пользователя (all5, ничья в пользу
  отличающейся конфигурации, D1 = 3/5 с предупреждением) зафиксированы в плане до прогонов.
- Расхождение карты «пары с 2+ спанами: g3 ~55» с фактом (8 пар на выходе чемпиона) раскрыто в
  `README.md` §1 и `evidence/diagnostics_open.json` (`anatomy_counts`); hold-out не трогали.
