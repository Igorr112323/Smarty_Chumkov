# Этап 1 — внутренний черновик, не отправлять

**P28-CLOSE, внутренний черновик, не отправлять:** «Работы выполнены в полном объёме (задачи 1–5 ТЗ), цель достигнута по двум уровням из трёх, по третьему фактическое значение 0.369 (frozen TV0/e6, внешний TRAIN outer-OOF); дополнительные пометки: 0.375 — адаптивный TRAIN outer-OOF (P25), 0.306 — однократный VAL с историей использования, .694/.304 — требует подтверждения научрука». [Чек-лист и технические исключения](tz-checklist.md); применимость уровней и .694/.304 подтверждает научрук. Lexical package не отождествляется с frozen.

## Фактические значения frozen TV0/e6 TRAIN FULL5 OOF

| Уровень | F1 | FPR | TP / FP / FN / TN |
|---|---:|---:|---|
| Токен | .552562664 | .313318452 | 4431 / 4211 / 2965 / 9229 |
| Ответ | .516129032 | .227528090 | 96 / 81 / 99 / 275 |
| Span | .369230769 | token FPR .313318452 | 72 / 105 / 141 / — |

Это OOF development, не protected acceptance; значения с иными профилями или на reused VAL сюда не подставляются. Цели product и формальные M1–M8 различаются: см. `docs/protocol.md` §12. Вывод о достижении целей на двух уровнях и полноте выполнения задач 1–5 требует отдельной проверки соответствия ТЗ и принятия научруком; по указанным только OOF цифрам его подтверждать нельзя.

## Потолок и динамика

X = .992907801 @ tokenFPR .009672619: gold-aware joint oracle текущего native candidate pool на C-only dev, TP/FP/FN 210/0/3; это не качество модели и не outer-OOF. Подробности: [P4 аудит](p4-ceiling-audit.md). Top-1 gold-aware oracle .948148148 на том же C-only dev; P5 .299754300, P6b .369230769 (adaptive development); W5 .36649, W6 .35884, W7 .32746, W8 .36031 — соответствующие собственным настройкам outer OOF кампаний; их token FPR и источники различаются. Decoder sweep на own-C и W3 token-run — не оценка нового FULL5.

P28: задача 5 закрыта с исключениями P28-CLOSE; формулировка приведена в P28-CLOSE с зафиксированными исключениями. [Чек-лист](tz-checklist.md); .99291 — gold-aware C-only oracle, а не качество модели.

Указанная пользователем пара answer .694/.304 пока не имеет аутентифицированной привязки source/profile/metric scope и не подставляется в строку frozen TV0/e6; см. `docs/protocol.md` §12 и `docs/reports/v7-parallel-token-answer-sweep-FULL5.md`. Ранее X был не измерен; позднее измерен как указано выше.

## Происхождение показателя answer .694/.304

**Требует подтверждения научрука.** [Протокол §12.1](../protocol.md#121-уже-существующая-допустимая-full5-точка) дословно: «Указанный пользователем reference0.694@0.304 здесь ещё не аутентифицирован по source/profile/metric scope. Его уровень не угадывается: он не заменяет pair-existence0.516129@0.227528 у данного frozen профиля и не переносится на токены». [Отчёт parallel sweep](v7-parallel-token-answer-sweep-FULL5.md#решение) также не подтверждает его. Для token .552562664/.313318452 источник и профиль указаны в §12.1; этот результат — TRAIN outer-OOF, не protected acceptance. X измерен в [filtered-C аудите](p4-ceiling-audit.md#p4-финал-2-фактический-filtered-c-oracle--c-only-dev); прежний статус N/A является историческим.

P6b повторно получил frozen значения, а не новое улучшение: [P6 аудит и FULL5](p6-first-loss-audit.md). P5/P6b — adaptive TRAIN development после pooled C-аудита, не protected acceptance; VAL и held не открывались.

P7 проверил forced emission на сохранённом W7 answer gate: `.361858191 @ .384895833` (adaptive TRAIN FULL5), улучшения frozen не получено; [отчёт и raw](p7-forced-emission.md). Идентичность gate с показателем .694/.304 не установлена, **требует подтверждения научрука**.

## Итог кампании и источник потерь

Кампания P2–P7 закрыта, консолидация выполнена; решение о продолжении принимает заказчик. На собственном C first-loss 145 FN: 110 пустой вывод, 33 threshold, 2 ложный лидер, 0 cap и 0 прочее; gate выключен. Это C-only диагностика, не разложение 141 outer-T FN. Joint oracle охватывает 210 из 213 gold с IoU≥.5. В проверенных классах рычагов с правдоподобным EV не осталось; это не доказательство невозможности улучшения за рамками проверенного. [Итог кампании](campaign-final-2026-12.md).

По новому разрешению позднее проверены P8–P10: `.264264264 / .367647059 / .355000000` SpanF1 на adaptive TRAIN FULL5, все ниже frozen; [raw и FPR](p8-p10-program-summary.md). Это не независимая приёмка.

### Final P20 / P19b / P21b engineering repairs

See [campaign addendum](campaign-final-2026-12.md#final-engineering-repair-campaign-addendum-p20-p19b-p21b) and raw fold reports [P20](p20-recovered-results.md), [P19b](p19b-results.md), [P21b](p21b-results.md). Adaptive TRAIN FULL5: P20 .042105/.066592; P19b and P21b .000/.000 (all C abstain). P20 has a disclosed nonblind targeted shard replay; P21b full-document presentation is 551/551 T, but training retains 96-token EN prefixes. The P21b coarse score bins do not prove absence of within-bin class separation. No new >.372@≤.40 winner, no new VAL, held closed. Stop new classes without separate authorization.

### P22–P23 gate-only addendum

[P22](p22-gate-results.md): token AUC .529564, answer AUC .650591 after 256/256 full-document EN chunk training; preregistered joint C gate fails. Answer-level separation exists in this exploratory statistic; no P22 T. [P23](p23-gate-results.md): emitted frozen TP/FP 68/93; best pooled candidate AUC .557559 (P9), so **complementarity gate failed**, no P23 T or veto evaluation. Both are adaptive TRAIN and neither is evidence about all related approaches. CI 50095230864 and 50106294451; no new VAL, held closed. [Campaign consolidation](campaign-final-2026-12.md#p22p23-gate-addendum).

### P24-A authorized FULL5 closure

Precommitted boundary-snap choice changed one span on C and zero on T. Adaptive TRAIN FULL5 span 72/105/141, F1 .369230769 at tokenFPR .313318452, identical to frozen; ΔF1/ΔFPR versus GBM+small +.002738623/+.005580357. [Matrices, canary and provenance](p24a-results.md); no VAL/held and no new winner. This result applies to the registered policy only; other P24 fallback diagnostics were not all measurable without refitting.

### P25 adaptive TRAIN candidate

Own-C-selected conservative frozen-empty fallback attained T span 75/112/138, F1 .375 @ tokenFPR .327158, vs frozen .369231/.313318 and GBM+small .366492/.307738. Two policy vectors were preregistered; C/T TRAIN adaptive, not a blind or VAL result. [Full details](p25-results.md). Fold-specific configuration requires a prespecified single VAL profile; VAL and held remain closed.

### P26: one authorized historically reused VAL

Single fixed .65 fallback profile: VAL span 15/34/34, token 1014/1217/505/2228, answer 27/22/19/82, F1 .306122449 at FPR .353265602; frozen .25/.299274311 and GBM+small .343434343/.381712627. [Paired results, C reproduction and access](p26-val-results.md). P25 .375/.327158 is adaptive TRAIN; this VAL was previously exposed, not independent blind confirmation. Held closed; no retry or policy tuning.

### P27 — TRAIN development dispersion

[Registered FULL5](p27-results.md): deterministic three-seed native head bag equals frozen at 72/105/141, .369230769/.313318452; regularized head 59/84/154, .331460674/.284375. Fold F1 population SD .102124 vs .090657 respectively, a five-fold descriptive statistic, not a causal or generalization-variance conclusion. P25 .375/.327158 remains adaptive TRAIN and P26 .306122/.353266 one-time reused VAL of a different common-threshold profile; held closed. Proposed two-of-three-level TЗ completion wording remains for scientific-supervisor verification, not blind acceptance.
