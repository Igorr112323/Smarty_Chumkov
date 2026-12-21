# Серия 42b. Воспроизведение

## Окружение

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install -q numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0 pyyaml pytest
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

Закреплённые версии: numpy 1.26.4, scipy 1.14.1, scikit-learn 1.5.2 (то же окружение, что в сериях 40–42; в среде с sklearn 1.9.1 обучение не воспроизводится). Для `tools/rule42b.py` нужны только стандартная библиотека и `spanver` (стемминг, content/words); numpy/scipy/scikit-learn используются только лабораторным скриптом сеток и фолдов.

## Данные и пакет

```sh
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild
```

Ожидается `all_pass: true` (`train.jsonl` SHA-256 `9d435b3a…fa00a`, `val.jsonl` `d2f1bccd…016e6`) и `spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`. `spanver/`, веса, `package.sha256` и `docs/protocol.md` не менялись.

## Открытые срезы

```sh
/tmp/venv_pin/bin/python -m tools.rule42b dry --out out/rule42b
```

Пишет `out/rule42b_open.json` (копия — `evidence/rule42b_open.json`). Ожидаемые строки (база → вето серии 42 → 42b):

- val: покрытие 0,5932 (35/34/14) → 0,6168 (33/25/16) → 0,6168 (33/25/16); строгий IoU 0,4915 → 0,5047 → 0,5047; токены 0,5957/0,2981 → 0,6101/0,2415 → 0,6343/0,2415; ответы 0,6667/0,2885 → 0,6990/0,2019 → 0,6990/0,2019.
- gold_v3 551: покрытие 0,5000 (143/216/70) → 0,5138 (140/192/73) → 0,5248 (143/189/70); 1:1 0,4868 → 0,5000 → 0,5111; строгий IoU 0,4374 → 0,4481 → 0,4556; токены 0,5573/0,3770 → 0,5633/0,3537 → 0,5838/0,3579; ответы 0,6533/0,3961 → 0,6780/0,3287 → 0,6780/0,3287.

## Отложенная часть (одно измерение, только счётчики)

```sh
/tmp/venv_pin/bin/python -m tools.rule42b once --out out/rule42b
```

Читает blob `f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c` (`artifacts/gold1200_v3.jsonl`, SHA-256 `9103985134…a9e5`), проверяет SHA/размер среза 351 по `data/frozen_manifest.json` (`27be1f7e…ea981`, 2 394 677 байт), вызывает замороженный `verify` 351 раз и пишет только агрегаты (`out/rule42b_once.json`, копия — `evidence/rule42b_once.json`). Это третье измерение отложенной части; предыдущие раскрыты. Ожидается: база 0,3950 (95/138/153) → вето 0,4000 (94/128/154) → 42b 0,4359 (102/118/146); токены 0,4166/0,3547 → 0,4199/0,3403 → 0,4460/0,3722; ответы 0,6163/0,4541 → 0,6306/0,4058 → 0,6306/0,4058; все три строки не закрыты.

## Диагностика открытых срезов

```sh
PYTHONHASHSEED=0 /tmp/venv_pin/bin/python out/lab42/build_diag42b.py
```

Пишет `docs/reports/release42b/evidence/diagnostics_open.json`: сетка `wu` 0,08–0,25 на обоих срезах; устойчивость порога по 5 doc-изолированным фолдам (`wu_only` — 0,08 во всех фолдах; «И»-комбинации — неустойчивы); сетка рычага 2 (`wu≥t → весь ответ`) и фолдовая устойчивость (положительная дельта во всех фолдах при `t` ∈ 0,84–0,90); проверка победы и порогов договора на открытых срезах.

Лаборатория (`out/lab42/`, git-игнорируется): `harness.py`, `claims42.py`, `build_feats.py`, `cache42.py` (восстановлены из серии 42, сверены с `tools.rule42.unsupported_share` — 0 расхождений на 150+551), `dobivka_lib.py`, `dobivka_lever2.py`, `dobivka_ext.py`, `dobivka_oof.py`, `dobivka_select.py`, `build_diag42b.py`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py tests/test_ranker.py -q   # 21 passed
git status --short   # новые файлы серии 42b: tools/rule42b.py, tests/test_rule42b.py, docs/reports/release42b/, docs/reports/release42/plan_dobilka.md
sha256sum tools/rule42b.py tests/test_rule42b.py docs/reports/release42b/evidence/*.json
```
