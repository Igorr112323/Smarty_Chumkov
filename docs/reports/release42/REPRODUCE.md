# Серия 42. Воспроизведение

## Окружение

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install -q numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0 pyyaml pytest
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

Закреплённые версии: numpy 1.26.4, scipy 1.14.1, scikit-learn 1.5.2 (то же окружение, что в сериях 40–41; в среде с sklearn 1.9.1 обучение не воспроизводится). Для самого правила `tools/rule42.py` нужны только стандартная библиотека и `spanver` (стемминг, content/words) — numpy/scipy не используются.

## Данные

```sh
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
```

Ожидается `all_pass: true`; `train.jsonl` SHA-256 `9d435b3a…fa00a` (12 641 265 байт), `val.jsonl` `d2f1bccd…016e6` (150 пар).

## Пакет

```sh
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild
```

Ожидается `spanver-0.2.3.zip` 392 364 байта, SHA-256 `d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec`. `spanver/`, веса, `package.sha256` и `docs/protocol.md` не менялись.

## Открытые срезы

```sh
/tmp/venv_pin/bin/python -m tools.rule42 dry --out out/rule42
```

Пишет `out/rule42_open.json` (копия — `evidence/rule42_open.json`). Ожидаемые строки:

- val: база 0,5932 (35/34/14), токены 0,5957/0,2981, ответы 0,6667/0,2885 → правило 0,6168 (33/25/16), токены 0,6101/0,2415, ответы 0,6990/0,2019.
- gold_v3 551: база 0,5000 (143/216/70), токены 0,5573/0,3770, ответы 0,6533/0,3961 → правило 0,5138 (140/192/73), токены 0,5633/0,3537, ответы 0,6780/0,3287.

## Отложенная часть (одно измерение, только счётчики)

```sh
/tmp/venv_pin/bin/python -m tools.rule42 once --out out/rule42
```

Читает blob `f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c` (`artifacts/gold1200_v3.jsonl`, SHA-256 `9103985134…a9e5`), проверяет SHA/размер среза 351 по `data/frozen_manifest.json` (`27be1f7e…ea981`, 2 394 677 байт), вызывает замороженный `verify` 351 раз и пишет только агрегаты (`out/rule42_once.json`, копия — `evidence/rule42_once.json`). Ожидается: база 0,3950 (95/138/153), токены 0,4166/0,3547, ответы 0,6163/0,4541 → правило 0,4000 (94/128/154), токены 0,4199/0,3403, ответы 0,6306/0,4058; все три строки не закрыты.

## Лаборатория (игнорируемый `out/lab42/`)

- `harness.py` — подсчёт покрытия ≥ 0,5, 1:1, строгого IoU, токенов, ответов (идентично `tools/rule39.py::metrics`).
- `claims42.py` — извлечение утверждений и счётчики несоответствий (NUM/ENT/NEG/MOD, `score_unit`, `DocIndex`).
- `build_feats.py`, `cache42.py`, `cand42.py` — признаки строк (50 шт.), кэш предложений/клауз/несоответствий, кандидаты.
- `pipeline42b.py`, `two_stage.py`, `confound_sweep.py`, `composite42.py` — гейт и локализаторы, сетки порогов, проверка конфаундов.
- `final_diag.py` — собирает `evidence/diagnostics_open.json` (локализаторы, конфаунды, обученные гейты, устойчивость порога по фолдам, AUC признаков).
- `embed42.py` — локальные хеш-эмбеддинги (SVD-64), диагностика AUC 0,33/0,30 → отключены.

Тесты: `/tmp/venv_pin/bin/python -m pytest tests/test_rule42.py tests/test_rule39.py tests/test_ranker.py tests/test_package.py -q` → 16 passed.

## Целостность

```sh
git status --short   # только новые файлы серии 42: tools/rule42.py, tests/test_rule42.py, docs/reports/release42/
sha256sum tools/rule42.py tests/test_rule42.py docs/reports/release42/evidence/*.json
```
