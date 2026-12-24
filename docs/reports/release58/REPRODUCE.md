# Воспроизведение волны 58

Среда: пины поставки `requirements.txt` (Python 3.13), `PYTHONHASHSEED=0`,
`OPENBLAS_CORETYPE=Haswell`, `OMP_NUM_THREADS=1`; пакет `spanver-0.2.3.zip` sha256
`d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec` (392 364 байта, `all_pass=true`);
numpy 1.26.4 / scipy 1.14.1 / scikit-learn 1.5.2 / joblib 1.4.2 / pyyaml / pytest.

## 1. Восстановление и пересборка

```bash
git fetch origin && git reset --hard origin/arena/a2172796-smarty-chumkov   # HEAD >= коммит волны 58
python3 -m venv /tmp/venv_pin && /tmp/venv_pin/bin/pip install -q "numpy==1.26.4" "scipy==1.14.1" \
    "scikit-learn==1.5.2" "joblib==1.4.2" pyyaml pytest
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild   # all_pass=true
python3 -m tools.wave41_gen    # -> out/lab41/wave41_v2_pairs.jsonl, sha c9908562...032d7e, 6 428 963 байта
```

## 2. Лаборатория (в `out/`, не коммитится)

Кэши и библиотеки волн 51/53/56/57 (`out/lab51/lib51.py`, `out/lab53/lib53.py`, `out/lab56/lib56.py`,
`out/lab57/lib57.py`) пересоздаются по `docs/reports/release57/REPRODUCE.md` §1–§2. Волна 58 добавляет:

- `out/lab58/lib58.py` — `transform58(pair, feat, lever2, max_spans, t_loc2, t_span)` поверх
  `lib57.transform57`; `gates58(fv, fg, cv, cg)` — гейты волны 58 с единственным объявленным
  ослаблением `TOKF_RELAX = 0.002` (G1: токены F1 ≥ rule53 − 0,002; G2: cov/ansf не ниже rule53 и
  tokr/ansr не выше rule53, допуск 0 — строгое прочтение; G3: потолки 0,383 / 0,58 / 0,37 —
  абсолютные пороги договора; `pass_main` — основное прочтение: G1 + G3 + cov/ansf не ниже rule53).
- `out/lab58/search58.py` — сетка 24 конфигураций lever2 {on,off} × max_spans {1,2,3} ×
  t_loc2 {0.805,0.90} × t_span {0.30,0.35} на val/g3/wave41, оба прочтения гейтов, crit_f1,
  improves_w41, отличия от rule53 (`evidence/grid_open58.json`).
- `out/lab58/diag58_identity.py` — координатная сверка прошедших конфигураций со ВСЕМИ 15 измеренными
  правилами (`tools/rule42.py`…`rule57.py` и сырой выход продукта) на 701 открытой паре и на 900
  парах wave41 (`evidence/identity58.json`).
- `out/lab58/folds58.py` — D1-фолды sklearn `GroupKFold(5)` по `str(min(doc_ids))` для четырёх
  конфигураций + проверка координатного тождества `l2[on]/ms[1]/tl2[0.805]` и `tl2[0.900]`
  (`evidence/folds58.json`).
- `out/lab58/diag58_landing.py` — отличия победителя от правил 53 и 57: координаты, слова, попадание
  в эталон, полные счётчики (`evidence/landing58.json`).

## 3. Кандидат и замер

```bash
/tmp/venv_pin/bin/python -m pytest tests/test_rule58.py tests/test_rule57.py tests/test_rule54.py \
    tests/test_rule53.py tests/test_rule52.py tests/test_rule50.py tests/test_rule49.py \
    tests/test_rule48.py tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py \
    tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py \
    tests/test_rule39.py tests/test_package.py -q      # 151 passed (139 прежних + 12 новых)
/tmp/venv_pin/bin/python -m tools.rule58 dry  --out out/rule58   # открытые счётчики, ДО замера
/tmp/venv_pin/bin/python -m tools.rule58 once --out out/rule58   # ОДИН 16-й замер отложенной части
```

`dry` пишет `out/rule58_open.json` и не читает отложенную часть. `once` восстанавливает held-351 из git
blob `f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1a`, сверяет дайджесты (`27be1f7e…8ea981`, 2 394 677
байта), измеряет один раз и пишет ТОЛЬКО агрегатные счётчики в `out/rule58_once.json`. Шестнадцатый
замер уже проведён в этой волне — повторно `once` запускать нельзя.

## 4. Правило поставки (зафиксировано до замера, план §7)

Закрытая строка ⇔ Фрагменты cov ≥ 0,50; Токены tokf ≥ 0,50 И tokr ≤ 0,40; Ответы ansf ≥ 0,58 И
ansr ≤ 0,37. Порядок: больше закрытых строк → меньше сумма незакрытых зазоров → чемпион rule53.
Итог 16-го замера: закрытых строк 1 = 1 («Ответы»), сумма зазоров rule58 0,038083 > 0,037557 у
rule53 → **поставка остаётся на `tools/rule53.py`**; `tools/rule58.py` — инструмент замера, не поставка.
