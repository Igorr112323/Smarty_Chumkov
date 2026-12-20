# Серия 40. Воспроизведение

## 1. Сборка пакета

```sh
python3 -m tools.build_package --out out/tmpbuild
python3 tools/verify_package.py --directory out/tmpbuild
```

Ожидается `spanver-0.2.3.zip` 392 364 байта, SHA-256
`d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec`.
Пакет не менялся; `spanver/`, веса, `package.sha256` и `docs/protocol.md` не
затрагивались.

## 2. Открытая val (150 пар) и отложенная часть (351 пара)

```sh
python3 -m tools.rule39 dry    # val 150, пишет out/rule39_dry.json
python3 -m tools.rule39 once   # held 351, пишет out/rule39_once.json
```

`dry` берёт `out/data/val.jsonl` (SHA-256 `d2f1bccd…`). `once` читает
git-объект `f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c`
(`artifacts/gold1200_v3.jsonl`, SHA-256
`910398513413d8a2896fdc8e1d13b716220ce0199a81c29cd39472e87951a9e5`),
проверяет SHA-256 и размер канонического среза 351 пары по
`data/frozen_manifest.json` (2 394 677 байт, SHA-256
`27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981`) и
вызывает `spanver.product.verify(answer, document, backend='compact')` из
распакованного ZIP 351 раз. В каждом запуске считаются два набора: базовый
(без постобработки) и с замороженным правилом (порог по риску 0,34, отступ 40
символов, слияние одинаковых координат по большему риску). Пишутся только
счётчики, ни один интервал и ни один текст не выводятся.

Копии результатов обоих запусков лежат в `evidence/rule39_dry.json` и
`evidence/rule39_once.json` (поля `utc` и `mode` совпадают с запуском;
пересчёт детерминирован).

## 3. Сетка на открытых срезах и диагностика на отложенной части

Скрипты лаборатории серии лежат в игнорируемом каталоге `out/lab/` и в
репозиторий не входят; их результаты сохранены в `evidence/`.

- `grid39d.py` — 12 порогов × 15 режимов на val 150 и `gold_v3` train 551:
  46 конфигураций проходят все пять условий на обоих срезах
  (`evidence/open-grid.txt`).
- `grid39e.py`, `grid39f.py` — расширенная сетка (порог до 0,90, отступ до 300,
  двухуровневые политики): ещё 7 конфигураций (`evidence/open-grid-extended.txt`).
- `held_diag.py`, `held_diag2.py` — пересчёт всех 50 уникальных прошедших конфигураций (46 + 4; в файлах 53 строки из-за пересечения сеток) на
  закэшированных выходах замороженной модели для 351 пары, только счётчики, без
  новых вызовов модели (`evidence/held-diagnostic.txt`,
  `evidence/held-diagnostic2.txt`): ни одна не закрывает все три строки.
- `ceil_rule.py` — потолки при том же правиле покрытия
  (`evidence/ceilings-rule.txt`).

Лабораторные скрипты создают кэш выходов `out/lab/p39_{val,g3,held}.json`
однократным вызовом `spanver.product.verify` на пару, затем пересчитывают
метрики; оба этапа не зависят от времени и случайности.

## 4. Проверка целостности

```sh
git status --short              # ожидаются только новые файлы серии 40
sha256sum tools/rule39.py docs/reports/release40/evidence/*
```

`spanver/`, `weights/`, `data/`, `package.sha256`, `docs/protocol.md` и отчёты
серий 37 и 39 не изменены.
