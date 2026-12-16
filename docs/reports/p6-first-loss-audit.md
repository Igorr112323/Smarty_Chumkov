# P6 — first-loss и missing signal (C-only): регистрация измерения

Зарегистрировано до доступа к P6 payload: пять исходных own-C, frozen scorer, исходный max_spans=1, gate выключен. Только aggregate, без T, VAL, held, без fit. Это adaptive development, не blind test. 145 FN разделяются взаимоисключающим порядком: (a) нет предсказанного спана (gate отключён, это не доказательство gate-ошибки), (e) нет IoU≥.5 кандидата, (b) все IoU≥.5 ниже threshold, (c) снятие max_spans восстанавливает данный gold в evaluator matching, (d) выбранный span имеет IoU<.5 к данному gold при наличии IoU≥.5, иначе остаток overlap/NMS. Первенство (e) над (b), а (a) над всеми остальными предотвращает двойной учёт; (a) включает threshold abstention и неизбежные прочие пустые исходы. Matching: predicted order, наибольший IoU≥.5, при равенстве исходный gold index. Ограничение: это диагностическая последовательность, не уникальная причинная атрибуция.

Контрфакты: threshold=0 для всех пар, включая clean; и threshold=0 только для пар с категориями (b), oracle-scoped, не применимая в продакшене политика. Gate=None во всех folds, поэтому снятие gate отдельно имеет нулевой эффект. Цена считается из семи source-bound счётчиков. Для saved grid — точная pooled Pareto граница максимума TP при tokenFPR≤.40; это C-oracle граница, не оценка T. Распределения 16 saved features: среднее, медиана, std для самого высоко оценённого IoU≥.5 кандидата каждого gold, ложного лидера положительной пары и лидера clean-пары; пересечение групп возможно.

Решение после измерения по критериям задания; до любого T — отдельная предрегистрация policy. Для ветки признаков разрешены исключительно сохранённые/fit-free сигналы; новый scorer fit запрещён.

## Decision и предрегистрация P6b (до T)

CI [49827505535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49827505535), job `153526361584`, [Checks 153527687292](https://github.com/Igorr112323/Smarty_Chumkov/runs/153527687292), SHA-256 `cf824c867ad3669a66c122934944c2bc3384cb29a02521af307b6f01b52ec3f7`, 413 passed, 3 xfailed. Одно выполнение aggregate, несмотря на историческое название CI шага «two deterministic builds».

| Категория | FN | folds 0–4 |
|---|---:|---|
| (a) пустой вывод | 110 | 14 / 35 / 24 / 26 / 11 |
| (b) threshold отсёк все подходящие, при непустом выводе | 33 | 10 / 3 / 5 / 8 / 7 |
| (c) снятие max_spans восстанавливает gold | 0 | 0 / 0 / 0 / 0 / 0 |
| (d) выбран ложный лидер, подходящий есть | 2 | 1 / 1 / 0 / 0 / 0 |
| (e) подходящего кандидата нет при непустом выводе | 0 | 0 / 0 / 0 / 0 / 0 |
| Прочий overlap/NMS | 0 | 0 / 0 / 0 / 0 / 0 |

Итого (a)+(b)=143/145. Frozen gate=None во всех folds: его удаление ΔTP=0, ΔspanFP=0, ΔtokenFPR=0. Глобальный threshold=0, все 551 пар включая clean: `130/421/83`, tokens `6276/11255/1120/2185`: ΔTP=+62, ΔspanFP=+328, tokenFPR .332068452→.837425595, Δ=.505357143. Снятие threshold только на oracle-выбранных (b)-парах: `68/93/145`, token `4067/4463/3329/8977`, все Δ=0: лидер и без того проходит, max_spans=1; это не доказывает отсутствие пользы совместной смены decoder. Это условный по gold диагностический срез, не реализуемая политика.

Saved C-grid pooled oracle при tokenFPR≤.40: 114 TP (+46), 1154 FP, tokenFP 5370/13440=.399553571. Глобальный выбор складывает разные fold-policy и оптимизирует TP, не F1; цена FP и C-overfitting делают эту границу не прогнозом. Формальный критерий (a)+(b) и ≥+8 TP выполнен, поэтому выбирается **policy-only P6b**, не новый scorer. Регистрируется ровно одна политика: на каждом собственном C взять из 12 исходных декодеров × thresholds .00…1.00 плюс abstain policy с максимальным span F1 при tokenFPR≤.40; tie-break меньшая tokenFPR, затем меньший исходный индекс grid. После фиксации всех пяти policy — применить frozen scores к исходным T; никаких новых fit или T tuning. FULL5 — adaptive TRAIN development, не blind test.

Crash recovery: первый P6b dispatch [49829266733](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49829266733) остановился на guard, до payload; публикация failure receipt тоже завершилась ошибкой, probe остался in-progress. Логи через GitHub results receiver из текущей среды недоступны (EOF), причина не установлена. Run изолирован по ID/head/job/step и пустому набору артефактов; политика не изменена, T не открывался. Повтор — новый dispatch, не rerun.

Второй P6b dispatch [49829764445](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49829764445), job `153534299703`, check `153536407315`: `non_allowlisted_request` в начале collect, до чтения T и выбора policy. Причина: DAG ошибочно запрошен через исторический ограниченный reader вместо уже применяемого source-bound `p4_member`; исправлено точечно. Receipt `verified_artifacts=0` отражает control counter, не доказательство отсутствия загрузки ZIP; C/T значения не вычислялись. Новый dispatch после карантина.

Третий dispatch [49831202896](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49831202896), job `153539389710`, check `153540554019`: guard и failure publisher завершились ошибкой за секунду, probe остался открытым; collect пропущен, T не открывался. Деталь ошибки из недоступного results receiver не восстановлена. Точечный карантин и новый dispatch без изменения policy.
