# Серия 47. Воспроизведение

Волна 47: новый инструмент `tools/rule47.py` (расширение до всего ответа при `wu(answer) ≥ 0,82` **или**
доле ответа, покрытой выдачей продукта, `pshare ≥ 0,70`; композитная локализация предложений
`score = wu − 0,10·[чужое число]`, `max_spans = 1`, `t_loc = 0,805`, `t_low = None`, `pad = 0`; гейт и
сторона «добавить» — 43b). Рычаг A (мульти-фрагменты) не использован: после строгой изоляции по хэшам
документов осталась 1 новая многопановая пара (< 30). Выбранная конфигурация координатно отличается от
rule46 на 29 парах открытых срезов (5 val + 24 g3), поэтому отложенная часть 351 измерена **один раз**
(восьмое измерение; все предыдущие раскрыты в `README.md`). `tools/rule42.py`, `rule42b.py`, `rule43b.py`,
`rule44.py`, `rule45.py`, `rule46.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не
менялись.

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

## Открытые срезы (база, 42b, 43b, 44, 46, 47)

```sh
/tmp/venv_pin/bin/python -m tools.rule47 open --out out/rule47
```

Пишет `out/rule47_open.json` (копия — `evidence/open_baselines_47.json`). Строки 47:

- val 150: покрытие 0,6602 (34/20/15), токены 0,6453/0,2331 (1106/803/413/2642), ответы 0,7216/0,1538
  (35/16/11/88); справочно 1:1 0,6471 (33/20/16), строгий IoU 0,4902 (25/28/24);
- gold_v3 551: покрытие 0,5468 (146/175/67), токены 0,5955/0,3737 (5293/4985/2205/8353), ответы
  0,6695/0,3230 (156/115/39/241); справочно 1:1 0,5331 (141/175/72), строгий IoU 0,4537 (120/196/93);
- база 0.2.3: val 0,5932 (35/34/14) / 0,5957/0,2981 / 0,6667/0,2885; g3 0,5000 (143/216/70) /
  0,5573/0,3770 / 0,6533/0,3961; 42b/43b/44/46 — как в `docs/reports/release46/REPRODUCE.md`.

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule47 once --out out/rule47
```

Пишет `out/rule47_once.json` (копия — `evidence/rule47_once.json`), только счётчики. Ожидается:

- база: покрытие 0,3950 (95/138/153), токены 0,4166/0,3547 (2536/3513/3590/6392), ответы 0,6163/0,4541
  (106/94/38/113);
- 44/46: покрытие 0,4515 (107/119/141), токены 0,4663/0,3811 (3010/3775/3116/6130), ответы 0,6316/0,3720
  (102/77/42/130);
- **47**: покрытие **0,4731 (110/107/138)**, токены **0,4826/0,3962** (3196/3924/2930/5981), ответы
  0,6316/0,3720 (102/77/42/130); справочно 1:1 0,3864 (85/107/163), строгий IoU 0,2773 (61/131/187);
  кандидаты 0,1594/0,0280 (57/116/485/4027); вердикт: «Ответы» закрыты, «Фрагменты» (0,4731 < 0,50) и
  «Токены» (F1 0,4826 < 0,50) — нет; закрывающая строка не пишется.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule47.py tests/test_rule46.py tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 47: tools/rule47.py, tests/test_rule47.py, docs/reports/release47/
sha256sum docs/reports/release47/evidence/*.json
```

Ожидается 57 passed (8 из них — `tests/test_rule47.py`); `tools/rule42.py`, `rule42b.py`, `rule43b.py`,
`rule44.py`, `rule45.py`, `rule46.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab47/`, git-игнорируется)

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab47/build47.py         # кэш продукта + признаки предложений -> cache_val.jsonl / cache_g3.jsonl
$PY out/lab47/verify_lib.py      # 0 отличий от tools.rule46.py на 701 паре (проверка точности лаборатории)
$PY out/lab47/isolation47.py     # воронка изоляции рычага A -> isolation47.json (1 < 30 -> не используется)
$PY out/lab47/search47.py        # координатный спуск C<->B (658/336 конфигураций) -> search47.json
$PY out/lab47/inspect47.py       # выбранная точка, отличия от 46 (29 пар), D1 по фолдам -> inspect47.json
$PY out/lab47/build_diag47.py    # сборка evidence/diagnostics_open.json (до замера отложенной части)
```

Ключевые ожидаемые числа: изоляция — 2 уникальные пары mFAVA-артефактов (1 многопановая, обе в train), 0
новых; `Dataset/mFAVA_ru/test.json` — 248 held / 9 train / 10 не использованы, строгий адаптер разбирает 1
пару; пригодных новых многопановых — 1. Спуск: C0 658 → 540 проходят, crit +0,041045; B0 336 → 14
проходят, лучшее `t_whole 0,82, p_thresh 0,70, pad 0`, crit +0,046816, gm8 +0,026256; C1 658 → 44; B1
336 → 14 (сошлось). Отличия от rule46 — 29 пар (5 val + 24 g3). D1 — 3/5 фолдов.

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab47/{isolation47,search47,inspect47}.json`
  (`held_not_measured: true`); `out/rule47_once.json` копируется в `evidence/` после `once`.
- Волна 47 — 8-е измерение отложенной части; все семь предыдущих перечислены в
  `diagnostics_open.json` (`held_previous_measurements`) и в `README.md`.
