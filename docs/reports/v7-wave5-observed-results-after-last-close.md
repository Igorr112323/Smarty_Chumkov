# V7 — wave5: подтверждённые результаты и незавершённое закрытие

## 1. Факты

**Wave5 не закрыта.** По исходным CI-отчётам завершены все 60 новых encoder fits: base — 20, augmentation — 20, matched-repeat — 20; каждый — шесть эпох. Новых meta/fold-отчётов 19 из 20: base — фолды 0–3, остальные три ветки — 0–4. GBM+small и start/end ранее уже закрыты на пяти фолдах и не переобучались.

Общий base-pretrain: **5004/5004**. **388 updates повторены из-за отката checkpoint, crash-recovery**; это явно раскрыто, не повтор seed/запуска ради метрики.

Первый close [48683635483](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48683635483) остановился на скачивании входного артефакта base/outer4 **до meta-fit**, затем на скачивании в collector. Последний разрешённый close [49154917208](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49154917208) остановился на authored-тестах **до научных стадий**; новых fits и итогового collector нет. В точном окружении workflow локально воспроизведена моя ошибка bootstrap-конфигурации (неизвестный cycle); исправление проверено без запуска науки. Исходная исполненная регистрация не переписана. Оба разрешённых запуска использованы; третьего не было.

Проверены run/head/attempt, размеры и SHA-256 всех **688** aggregate payloads; в них — **120** CI-аудитов журналов. Для всех 120 повторно сверены хеши endpoint-событий, счётчики и курсоры, SHA манифестов и 60 prefix/finish-связей; для общего base — 15 связей секций crash-recovery. Это проверка аутентифицированных агрегатов, не независимое чтение исходных raw файлов. Сырые ZIP с оригинальными журналами, матрицами и tensors здесь независимо скачать не удалось; повторный сырой аудит второго запуска не состоялся. Это ограничение доказательств не скрывается.

## 2. Таблица

**Primary: C-budget 0.40, actual tokenFPR ≤ 0.40.** Чувствительности .35/.38 не использованы как T-selected fallback. Во всех полных пятифолдовых компонентах — исходные 551 пары, 213 gold spans; отрицательный token-знаменатель 13 440.

`FULL5 old` — ранее выполненный source-bound компонентный collector. `5/5 counts` — сумма TP/FP/FN и token-counts пяти аутентифицированных fold-отчётов, **не** успешно завершённый общий collector волны. Частичный base не ранжируется.

| Arm / контроль | Покрытие / основание | SpanF1 | actual tokenFPR | Span TP / FP / FN |
|---|---|---:|---:|---|
| GBM historical ≈ .372 | другая 3-fold процедура, не paired | 0.371560 | 0.376339 | 81 / 142 / 132 |
| GBM + small (fusion) | FULL5 old | 0.366492 | 0.307738 | 70 / 99 / 143 |
| ModernBERT-base | **4/5; outer4 отсутствует** | — | — | — |
| GBM + small + base | 5/5 counts | 0.316940 | 0.312500 | 58 / 95 / 155 |
| Gold augmentation — EXPERIMENTAL, human review NOT performed | 5/5 counts | 0.337596 | 0.346949 | 66 / 112 / 147 |
| Gold-repeat matched control | 5/5 counts | 0.325926 | 0.363914 | 66 / 126 / 147 |
| Start/end | FULL5 old | 0.339241 | 0.348586 | 67 / 115 / 146 |
| GBM rebuilt-system control, same V7 graph | FULL5 old | 0.325103 | 0.350521 | 79 / 194 / 134 |
| TV0/e6 stronger — frozen control | FULL5 old | 0.369231 | 0.313318 | 72 / 105 / 141 |
| Lexical-only native — frozen control | FULL5 old | 0.332494 | 0.373140 | 66 / 118 / 147 |
| Lexical-only projection — frozen control | FULL5 old | 0.344304 | 0.388318 | 68 / 114 / 145 |
| Mixed GBM+small+base+boundary | 0/5; оставлено для wave6 | — | — | — |
| Mixed GBM+base+boundary | 0/5; оставлено для wave6 | — | — | — |

Аугментация: experimental; **ручная проверка не выполнена**. Суммарная разница с её matched-repeat control: +0.011670 SpanF1; это не новый финальный научный вердикт.

### Чувствительности GBM+small — лучшего среди уже закрытых новых компонентов

Это результаты политик, выбранных на C при заданном budget, **не** подгонка к точному actual FPR на T и не окончательный победитель незавершённой волны.

| C-budget | SpanF1 | actual tokenFPR | Span TP / FP / FN |
|---:|---:|---:|---|
| 0.35 | 0.335227 | 0.247173 | 59 / 80 / 154 |
| 0.38 | 0.338889 | 0.262351 | 61 / 86 / 152 |
| 0.40 | 0.366492 | 0.307738 | 70 / 99 / 143 |

### Unrestricted — отдельно, не допускается к bounded-отбору

| Arm / контроль | SpanF1 | actual tokenFPR | Span TP / FP / FN |
|---|---:|---:|---|
| GBM + small (fusion) | 0.375000 | 0.488318 | 93 / 190 / 120 |
| GBM + small + base | 0.341151 | 0.489286 | 80 / 176 / 133 |
| Gold augmentation — EXPERIMENTAL, human review NOT performed | 0.357447 | 0.456622 | 84 / 173 / 129 |
| Gold-repeat matched control | 0.321932 | 0.512202 | 80 / 204 / 133 |
| Start/end | 0.355805 | 0.609077 | 95 / 226 / 118 |
| TV0/e6 stronger — frozen control | 0.360714 | 0.620536 | 101 / 246 / 112 |
| Lexical-only native — frozen control | 0.352313 | 0.715848 | 99 / 250 / 114 |
| Lexical-only projection — frozen control | 0.360902 | 0.701935 | 96 / 223 / 117 |

Все приведённые unrestricted-политики превышают actual FPR 0.40. Их F1 не является результатом основного критерия.

## 3. Вердикт

**Среди уже закрытых новых FULL5-компонентов лучший — GBM+small: SpanF1 0.366492 при actual tokenFPR 0.307738; >0.372 — нет, >0.45 — нет. Победитель всей wave5 не установлен: base остаётся 4/5.** Frozen TV0/e6 stronger = 0.369231 выше этого нового компонента.

## 4. Wave6

**Не запущена; run ID отсутствует.** Не выполнено обязательное условие «реальная FULL5 wave5 → полная таблица → итоговый вердикт». Лимит двух закрывающих запусков исчерпан; дополнительный технический запуск не был самовольно создан. Разрешение на источник RusLawOD и общий successor сохраняется; повторное согласование источника/лицензии не запрашивается.

Остаётся одна base/outer4 meta-head с C/T-завершением и общий collector; завершённые encoder/head/fold fits не повторяются. Общая цепочка wave6 (legal + действительно оставшиеся combinations) также ещё не готова: финальный общий collector, численный план и workflow не завершены и не проверены end-to-end. Реального legal intake, 8k+8k пакетов и legal fits не было. **VAL и held закрыты.**

Машиночитаемая таблица с исходными payload SHA, знаменателями и явно частичным base: `v7-evidence/learning-wave5-close/observed-components-after-last-close-failure.json`. Все новые 19 fold-агрегатов сохранены рядом; сырых TRAIN/legal/генерированных текстов в отчёте и Git нет.
