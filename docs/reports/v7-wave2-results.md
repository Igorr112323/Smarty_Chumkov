# V7 — волна2: числа кампании

**НЕ ПОЛНЫЙ ИТОГ.** Измеренных gold-folds: **0/40**; полных OOF-профилей: **0/8**. Оценки отсутствуют, а не равны нулю.

| Объём | Выполнено | Цель |
|---|---:|---:|
| Общий pretrain, optimizer updates |2503|5004|
| Полные synthetic epochs |1|2|
| Synthetic presentations |20024|40032|
| Gold first train-update подтверждены по логам |0|40|
| Gold outer folds завершены |0|40|
| Полные OOF-профили |0|8|

[Текущее продолжение волны2](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47914936641): старт с сохранённого cursor2502, подтверждён новый шаг2503. Выполненные префиксы не повторяются.

Старт каждого gold-fold подтверждается фактической записью первого train-update, не статусом DAG/очереди. Проверка ожидает завершения общего pretrain5004; отсутствие доступного лога не считается подтверждением старта.

## Полные OOF волны2

Пока отсутствуют. Сравнение arms по порогу .372 ещё невозможно.

| Reference | SpanF1 | actual tokenFPR | Span TP–FP–FN |
|---|---:|---:|---|
| Исторический GBM anchor, отдельная процедура |.371560|.376339|81–142–132|

## Неизмеренные профили — не входят в полную OOF-таблицу

| Профиль | Folds | SpanF1 | actual tokenFPR | Span TP–FP–FN |
|---|---:|---:|---:|---|
|CE×2/e5 minimal|0/5|—|—|—|
|CE×2/e5 goldstyle|0/5|—|—|—|
|CE×4/e5 minimal|0/5|—|—|—|
|CE×4/e5 goldstyle|0/5|—|—|—|
|CE×4/e6 minimal|0/5|—|—|—|
|CE×4/e6 goldstyle|0/5|—|—|—|
|CE×2/e6 goldstyle|0/5|—|—|—|
|focal×4/e5 goldstyle|0/5|—|—|—|

Stacking A-inner-OOF, lexical:DL50:50/80:20/90:10/95:5, lexical-only и short-error controls ещё не измерены.

Волна3 не выбрана: отсутствие OOF не означает «все arms≤.372». Сначала завершается текущая волна2.

Правило после полных чисел: лучший arm>.372 →20k×3epochs,лучший профиль,усиленный stacking,цель.45+; иначе отдельные arms: больше gold-эпох/веса, histogram TV≈0, clause-scale merge. Архитектура неизменна. VAL — только после>.372; held закрыт; контракт≥.50/≤.40 сохранён.

[Текущий численный срез2503](v7-evidence/learning-wave2-004/shared-section-2-progress-2503.json) · [Завершённый первый epoch2502](v7-evidence/learning-wave2-004/shared-section-1.json).
