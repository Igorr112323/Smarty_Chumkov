<!-- SPDX-License-Identifier: MIT; report scope: LICENSE-V7. -->
# V7 — wave3: фактический запуск и раздельные вклады

> **Уточнение критерия:** авторитетный итог wave3 — **SpanF1 при actual tokenFPR≤0.40**, не unrestricted. Отбор по C с бюджетом≤0.40; при равном C-F1 предпочтителен C-FPR≤0.38. Обязательная кривая для одного лучшего source/meta/decoder-family arm: C-budget0.35/0.38/0.40, actual OOF FPR и TP–FP–FN в каждой точке.
>
> Научное continuation budget40 уже поставлено в очередь: [run48278920323](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48278920323)@5eda80d, **pending/0jobs** при регистрации; это не готовые OOF числа.
>
> Run48271491330 закреплён на source5a4afeb и не hot-patchится. Уже обучаемые bases не прерываются и не повторяются. [Научное продолжение budget40](v7-wave3-budget40.md) переотберёт политики из его сохранённых C-grids/emissions без encoder/lexical/meta refits, затем автоматически выберет wave4 **только по полному bounded OOF**. Старый ANY>.372 ниже — история входа в wave3, не критерий её успеха/VAL/wave4.

## 1. Факты

[Wave2 завершена](v7-wave2-results.md):40/40folds,8/8full5foldOOF,551pairs/213spans каждый,40actual fold-starts/160base commits. [Run48271491330](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48271491330) запущен **один раз**, source `5a4afeb04b9553ed725e47fd10e68b3f59a0d09b`, stage=wave3/cycle=wave2-domain-001. Prepare job148190217458 **SUCCESS**; **10base jobs IN_PROGRESS, 30QUEUED**. [Реальный CI-decision](v7-evidence/learning-wave3-001/decision.json) подтвердил положительную ветку. Уже подтверждён **первый actual committed optimizer-update1 во всех10активных bases** — [численные commit-progress records](v7-evidence/learning-wave3-001/first-committed-updates-10.json), не просто DAG status/intent. [Квитанция](../../data/v7_learning_wave3_launch.json).

## 2. Числа, определившие ветку

|Контроль wave2 / full5fold|SpanF1|actual tokenFPR|Span TP–FP–FN|
|---|---:|---:|---|
|Лучший C-budget: CE-w2-e6-goldstyle/native stacking+DL|.354571|.303869|64–84–149|
|Лучший unrestricted: focal-w4-e5-goldstyle/native stacking+DL|.385356|.554315|100–206–113|
|Исторический GBM, другая процедура|.371560|.376339|81–142–132|

Literal **ANY>.372** выбирает положительную ветку, **не** прохождение полезности при FPR≤.40 и **не** контракт≥.50/≤.40. Бывший partial.380645 снизился до full.354571. [Все208arms,8профилей,40folds](v7-wave2-results.md).

## 3. Запущенная последовательность — пока без новых quality numbers

1. **Дешёвые gold e6/e8/e10 + decoder**: CE-w2-goldstyle от рабочего wave2-parent, общий прежний20k2epoch initializer;20completed e6base fits переиспользуются, не повторяются. e8/e10 меняют только gold epochs. Раздельные same-emission no-unit-merge/clause-scale arms, обе C-only objectives с actual T-FPR/counts. Уже существовавший clause decoder не объявляется новой архитектурой.
2. **Отдельный e6-TV0 generator arm**:120replay rows/60opposite-context pairs; matched positive-slot count равен own-A population для exact histogram bins. Короткие controls — отдельная явная смесь. Эта аллокация меняет arm/world mixture, поэтому **не чистая length-only causal ablation**. Нулевой matched-TV проверен только на authored examples; **campaign TV и качество ещё не измерены**.
3. **Depth отдельно**: единый дополнительный проход20016synthetic после сохранённых5004updates;2502new updates двумя section1251, итого7506updates/60048presentations/3passes. **Первые два прохода не повторяются**. Для добавленного прохода — **fresh AdamW/scheduler**, затем stateful resume между его секциями; **uninterrupted original3epoch schedule не заявляется**. ONE новый общий final initializer для depth-lane; focal-e5 gold recipe оставлен как у лучшего ANY wave2-parent.
4. **Обязательный stronger stacking+DL отдельно**: frozen encoder/lexical/IDF bases и честные A-inner-OOF emissions. Native meta:240iterations/15leaves, прочие params явно в decision; ordinary meta и decoder arms остаются рядом. Никакого fit на C/T.

Матрицы **max-parallel10**;80new base fits +20reused e6, без повтора успешных wave2fits/pretrain prefixes. Во всех phase-таблицах присутствуют оба лучших wave2controls, lexical-only и GBM anchor. Полные и partial OOF не смешиваются. Raw scores/predictions/matrices остаются CI-only. Архитектура и verification layer неизменны; новых auxiliary/code-gate dispatches нет. **VAL/held закрыты**. Планки>.372/.45+/контракт≥.50приFPR≤.40 не изменены.
