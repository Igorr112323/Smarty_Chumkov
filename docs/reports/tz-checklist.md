# Чек-лист ТЗ — P28


**P34:** [Полная карта метрик и технических статусов](full-metrics-map.md) — внутренний материал, не для Фонда.

**Внутренний черновик, не отправлять.** ТЗ и границы статусов сверены по указаниям заказчика; документы для Фонда готовит научрук. Значение F1 ≥ 0.50 — целевой ориентир по пп. 4.1 и 6, а не отдельное условие закрытия работ. Проверки ниже не являются приёмкой.

| Задача | Статус | Подтверждение / граница |
|---|---|---|
| 1 | Закрыта отчётами (по сверке заказчика) | [Протокол](../protocol.md), [итог кампании](campaign-final-2026-12.md), [ledger](current-research-ledger.md). |
| 2 | Закрыта отчётами (по сверке заказчика) | [Протокол](../protocol.md), [итог кампании](campaign-final-2026-12.md), [ledger](current-research-ledger.md). |
| 3 | Закрыта отчётами (по сверке заказчика) | [Протокол](../protocol.md), [отрицательные результаты](negative-results.md), [итог кампании](campaign-final-2026-12.md). |
| 4 | Закрыта отчётами (по сверке заказчика) | [Протокол](../protocol.md), [P27](p27-results.md), [ledger](current-research-ledger.md), [отрицательные результаты](negative-results.md). Оценки разных выборок и политик не смешивать. |
| 5 | **Закрыта с зафиксированными исключениями по P28-CLOSE** | ZIP SHA-256 `8911b0833d3530d93879ab3362317d729a57fd818ad4966facd4d344a1cee532`, 364425 B; [package CI 50148289105](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50148289105). [Регрессии 50156899799](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50156899799): full 2307 passed / 0 failed / 4 xfailed, clean 1850 / 0 / 4 в каждой версии Python, не весь набор единым запуском; общий CI красный по нулевым skips и V6 retired drift. [Speed 50156365931](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50156365931), [подробности и исключения](p28-laboratory.md), [repo-cleanliness](repo-cleanliness.md). HTTP/HTML проверены; ручной браузер по инструкции. Релизный tag `v1.0-stage1-lab` указывает на документированное состояние с этими оговорками. |

Сведения на этой странице не подменяют полные формулировки оригинала ТЗ. Веса могут поставляться отдельно по п. 4.2. Готовый lexical ZIP не объявляется frozen TV0/e6. Текущий статус и точные результаты — [отчёт P28](p28-laboratory.md).


## Сверка п.4.1/4.2 — P32

**Внутренний материал.** Решение о доработках остаётся за заказчиком. Эта сверка добавляет к ранее закрытой задаче 5 выявленные технические границы; само по себе прежнее закрытие не устраняет их. [Подробности и воспроизводимая синтетика](p32-tz-product-review.md).

| Пункт | Статус и выявленный разрыв | Доказательство |
|---|---|---|
| 4.1 п.3 — пять признаков на токен | В ZIP есть все пять `doc_attention_share`, `attention_entropy`, `cos_proximity`, `doc_overlap`, `uncertainty` во **внутреннем model-режиме**; default lexical три нейронных не считает, CLI/API массив не выдают. Соответствие названий двух лексических каналов точному тексту ТЗ не подтверждено. | `spanver/fast_features.py::answer_token_features`, `lexical_token_channels`, `ensemble.Predictor.__call__`; [инвентарь](p32-tz-product-review.md#пять-признаков-на-токен). |
| 4.1 п.4 — доля участия ИИ | Значение 0–1 и калибровка смеси источников есть; **оценка реальной AI-доли не подтверждена**: измеряется незакопированность предложений, не известное авторство. | `spanver/share_calibration.py::estimate`, `fit`, `share_calibration.json`; [демонстрация 0/.25/.5/.75/1](p32-synthetic-share.json) и [ограничения](p32-tz-product-review.md#доля-участия-ии--калибровка). |
| 4.2 — хранение | ZIP 364425 B; ZIP + отдельный encoder/config 120734164 B > 100 MB, < 1,5 GB; распакованная сборка + encoder/config 122295052 B. Зависимости не включены; полная установка и RAM не измерены. | `artifacts/package.json`, `weights/rubert-tiny2/manifest.json`, [расчёт](p32-tz-product-review.md#хранение-обновление-windows). |
| 4.2 — обновление с прежней версией | **Механизм не найден:** автоматическое сохранение и откат предыдущей версии в CLI/API не реализованы. | `spanver/cli.py`, `spanver/api.py`; [сверка](p32-tz-product-review.md#хранение-обновление-windows). |
| 4.2 — Windows 10+ | Windows `exe` lexical CLI smoke есть; ZIP/Python, web/API, model и именно Windows 10 отдельно не проверены. | [.github/workflows/exe.yml](../../.github/workflows/exe.yml), [CI 50164248172](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50164248172). |
