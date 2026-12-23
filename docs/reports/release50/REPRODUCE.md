# Серия 50. Воспроизведение

Волна 50: `tools/rule50.py` — правило 48 с одной заменой рабочей точки: вето спанов
`t_span = 0,30 → 0,35`. Сетка триггеров расширения (128) и связка `narrow`/`t_span` (100) дали
отрицательные результаты; прошла ограничения только калибровка `t_span = 35`. Замер отложенной части
(одиннадцатое измерение; все предыдущие десять раскрыты в `README.md`) показал хуже rule48 по строкам
покрытия/F1 (фрагменты 0,4709 против 0,4756, токены 0,4810/0,3723 против 0,4848/0,3756, ответы
0,6426/0,3043 против 0,6472/0,3140) — **поставка остаётся на правиле 48**. `tools/rule42.py` …
`tools/rule49.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не менялись.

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

## Открытые срезы (база, 42b, 43b, 44, 46, 47, 48, 50)

```sh
/tmp/venv_pin/bin/python -m tools.rule50 dry --out out/rule50
```

Пишет `out/rule50_open.json` (копия — `evidence/open_baselines_50.json`). Ожидается:

- val 150 — rule50 **идентичен** rule48: покрытие 0,6400 (32/19/17), токены 0,6343/0,2284
  (1071/787/448/2658), ответы 0,7021/0,1442 (33/15/13/89); 1:1 0,6263 (31/19/18), строгий 0,4646
  (23/27/26), кандидаты 0,2992/0,0178 (19/23/66/1266);
- gold_v3 551 — rule50: покрытие 0,5751 (136/124/77), токены 0,5968/0,3462 (5153/4618/2345/8720),
  ответы 0,6591/0,2809 (145/100/50/256); 1:1 0,5598 (131/124/82), строгий 0,4744 (111/144/102),
  кандидаты 0,3318/0,0236 (107/126/305/5216);
- rule48: g3 покрытие 0,5726 (136/126/77), токены 0,5961/0,3477 (5153/4638/2345/8700), ответы
  0,6561/0,2865 (145/102/50/254);
- база 0.2.3: val 0,5932 (35/34/14) / 0,5957/0,2981 / 0,6667/0,2885; g3 0,5000 (143/216/70) /
  0,5573/0,3770 / 0,6533/0,3961.

## Единственный замер отложенной части (одиннадцатое измерение)

```sh
/tmp/venv_pin/bin/python -m tools.rule50 once --out out/rule50
```

Пишет `out/rule50_once.json` (копия — `evidence/rule50_once.json`), только счётчики. Ожидается
(сравнение с чемпионом rule48 из того же файла):

- rule48: покрытие 0,4756 (107/95/141), токены 0,4848/0,3756 (3150/3720/2976/6185), ответы
  0,6472/0,3140 (100/65/44/142); 1:1 0,3859 (82/95/166), строгий 0,2729 (58/119/190);
- **rule50**: покрытие **0,4709 (105/93/143)**, токены **0,4810/0,3723** (3108/3688/3018/6217), ответы
  **0,6426/0,3043** (98/63/46/144); 1:1 0,3800 (80/93/168), строгий 0,2660 (56/117/192), кандидаты
  0,1516/0,0251 (53/104/489/4039);
- вердикт: «Ответы» закрыты (F1 ≥ 0,58, FPR ≤ 0,37), «Фрагменты» и «Токены» — нет; хуже rule48 по
  покрытию/F1 → поставка остаётся на 48.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule50.py tests/test_rule49.py tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 50: tools/rule50.py, tests/test_rule50.py, docs/reports/release50/
```

Ожидается 88 passed (10 из них — `tests/test_rule50.py`); `tools/rule42.py` … `tools/rule49.py`,
`spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab50/`, git-игнорируется)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab50/build_cache.py     # кэш пар: замороженный продукт + фичи (val 150, g3 551)
$PY out/lab50/sanity50.py        # конфигурация чемпиона = rule48: 0 отличий на 701 паре, числа совпали
$PY out/lab50/search50.py        # рычаг 1 (128) + сетка 2 чтение 1 (25) + диагностика (3) -> search50.json
$PY out/lab50/final50.py         # сетка 2 чтение 2 (75), диффы, фолды D1, выбор -> final50.json, selection50.json
$PY out/lab50/verify50_rule.py   # tools.rule50.transform = lib50: 0 отличий на 701 паре
$PY out/lab50/build_diag50.py    # evidence/diagnostics_open.json (до замера, held_not_measured: true)
```

Ключевые ожидаемые числа: множество отбора 224 конфигурации, прошли ограничения 2 (чемпион
`t_span=0.30` и `t_span=0.35`); критерии 0,072632 / 0,075053; диффы `t_span=0.35` против rule48 — 2
пары (`sber000511` w_sent 0.3125, `sber000557` w_sent 0.3000, обе с пустым эталоном); D1 чемпиона 3/5
(фолды 1 и 4), D1 победителя 4/5 (фолд 1: ответы F1 0,6374 против базы 0,6604); триггерные варианты —
все 128 нарушают неприкосновенность чемпиона (пример: `F1 0.85/0.80` — токены g3 [−243, −86, +243] на
27 срезанных парах); `narrow` — все margin нарушают; фолды `GroupKFold(5)` по `min(doc_ids)` g3,
размеры 111/110/110/110/110 (разбиение волн 43b–48).

## Примечания

- `evidence/diagnostics_open.json` собран ДО замера (`held_not_measured: true`, 10 предыдущих
  измерений раскрыты); замер — отдельный файл `evidence/rule50_once.json`.
- Пререгистрация `plan.md` (sha `0476ac07…aa36f1a6`) не переписывалась; строка плана о семенах сетки 2
  прочитана двояко, оба прочтения реализованы до выбора (раскрыто в `README.md` §5 и diagnostics).
- Уроки волны 49 (U1 — диагностика вне отбора; U2 — `t_span` активно в [0,25; 0,45]) соблюдены.
