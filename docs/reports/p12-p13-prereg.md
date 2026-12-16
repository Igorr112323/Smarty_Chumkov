# P12–P13: предрегистрация после P11

Adaptive TRAIN development. P11a/b завершились ниже обоих контролей. Никаких выводов о полном классе teacher. Поскольку P11 использовал frozen кандидаты и обученные независимые головы, проверяем две другие фиксированные идеи.

**P12 — новая генерация:** предложения ответа как span candidates (regex `[^.!?\n]+(?:[.!?]+|$)`, пробелы по краям исключаются; end inclusive), score = 1 − P(entailment), тот же локальный pinned teacher и детерминированное извлечение контекста P11. Это генератор, не пересечение с исходным candidate pool. Без fit. Для каждого fold own-C независимо выбирает threshold 0..1 с шагом .01 либо abstain, frozen max1, max SpanF1 при tokenFPR≤.40, tie: меньший FPR, abstain, индекс порога.

**P13 — teacher-frozen residual:** прежний candidate pool, frozen original candidate score p и teacher q=1−P(entailment), score=sigmoid(logit(clip(p,1e-6,1−1e-6)) + β(q−.5)), β∈{0,.5,1,2}. На own-C совместно выбирать β и threshold 0..1 либо abstain, frozen max1, max SpanF1 при tokenFPR≤.40; tie меньший β, меньший FPR, abstain, меньший индекс. Без fit. β=0 — независимая собственная C-калибровка frozen, не переименование сохранённой frozen policy.

Все 10 собственных C policies до доступа к T-coordinate/labels/emissions. Затем один FULL5 551/213, raw span, token и answer matrices по fold/pooled, paired Δ к обоим controls. T не использовать для tuning. Held закрыт; VAL только после >.372@≤.40. Сбой до T карантинируется, после T не подменяется новым отбором; любые повторные прогоны фиксируются. Учитель и подготовка модели — как в [P11](p11-teacher-prereg.md).
