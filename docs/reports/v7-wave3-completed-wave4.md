# V7: завершённая wave3 и следующий научный рычаг wave4

## Фактический аудит

- Source [48271491330](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48271491330) `5a4afeb0`: **137 success / 15 skipped / 0 failed**, всего152 jobs. Все15 пропусков — другие stages launcher, не отсутствующее обучение.
- Авторитетная C-budget.40 continuation [48278920323](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48278920323) `5eda80d5`: **32 success / 29 skipped / 0 failed**, всего61 jobs. Из29 пропусков16 — другие stages;2 — закрытый wave3 VAL;11 — историческая условная wave4/её VAL, выключенная прежней analysis-only веткой. Эта последняя политика заменена новым научным запуском ниже.
- **Все5 экспериментальных профилей + matched depth2 control завершили5/5 folds:551 pairs /213 gold spans; missing_fold_reports=[]**. Failures, cancellations и timeouts не обнаружены; повторять завершённое обучение не требуется.
- Все80 новых base summaries имеют `complete_schedule=true`: e8 —20 fits/7440 updates; e10 —20/9300; TV0 —20/5580; pretrain2+1 —20/4650. Итого26970 новых gold updates;20 e6 bases переиспользованы.
- **Свежая проверка исходных durable journals завершена в scientific48474256338**: все80 новых gold fits имеют фактические `batch_committed` optimizer-update1 и непрерывный журнал до полного schedule; journal→fit SHA совпали со всеми80 ранее аутентифицированными summaries. Плюс2 секции дополнительного pretrain: всего29472 actual committed records (26970 gold+2502 synthetic). Для20 e6 использованы существующие durable witnesses wave2, без повторных fits. Отдельные81 engine-progress reports не подменяют этот raw-journal аудит. [Фактические first/last records и SHAs](v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json).
- Дополнительный pretrain:2502 новых updates,7506 cumulative,60048 cumulative presentations. Секции1251 и2502 — кумулятивные cursors добавленной фазы, не3753 новых updates. Протокол **2+1 с новым AdamW/LR schedule добавленного прохода**, не uninterrupted3epochs.
- Проверены все20 TV0 style audits: matched-stratum exact word-length histograms и все quantile deltas равны0. По own-A:76–140 matched slots,3–7 отдельных short-control slots; TV всей смеси **0.037475–0.049505**, не0. Также изменена arm/world mixture: это не чистая причинная length-only абляция. C/T не использованы для style fit.
- 443 SHA/source/run-bound транспортных frames дали420 полных aggregate reports,0 incomplete; автор bot, run/SHA, payload size/SHA и report provenance сверены. Все raw corpora, score matrices и weights остаются CI-only.

## Основная таблица: FULL5, actual tokenFPR≤.40

Все wave3 строки: одинаковые551/213, primary **C-budget.40**, C-only выбор policy. «No-unit» и forced clause — раздельно откалиброванные семейства. Ordinary/stronger — настоящие A-inner-OOF native GBM+DL; lexical/IDF и encoder исключают одинаковые own-inner targets, C и T. Historical controls имеют свой ранее зафиксированный C-budget.35; GBM использует другую процедуру и не является paired comparison.

|Рычаг / контроль|SpanF1|actual tokenFPR|span TP–FP–FN|
|---|---:|---:|---|
|Предыдущая wave2 best (исторический C.35)|0.354571|0.303869|64–84–149|
|Historical GBM (другая процедура)|0.371560|0.376339|81–142–132|
|e6 / ordinary, C выбирает decoder|0.357724|0.326190|66–90–147|
|e8 / ordinary, C выбирает decoder|0.344648|0.330580|66–104–147|
|e10 / ordinary, C выбирает decoder|0.295890|0.329539|54–98–159|
|e6 / ordinary, no-unit|0.355795|0.324479|66–92–147|
|e8 / ordinary, no-unit|0.344648|0.330580|66–104–147|
|e10 / ordinary, no-unit|0.295890|0.321726|54–98–159|
|e6 / ordinary + forced clause|0.337950|0.310342|61–87–152|
|e8 / ordinary + forced clause|0.346883|0.310789|64–92–149|
|e10 / ordinary + forced clause|0.292135|0.300744|52–91–161|
|TV0 e6 / ordinary, no-unit|0.328767|0.313467|60–92–153|
|TV0 e6 / ordinary + forced clause|0.324022|0.291369|58–87–155|
|e6 / stronger, no-unit|0.287263|0.329092|53–103–160|
|e8 / stronger, no-unit|0.303797|0.322247|60–122–153|
|e10 / stronger, no-unit|0.309333|0.350521|58–104–155|
|**TV0 e6 / stronger, no-unit**|**0.369231**|0.313318|72–105–141|
|pretrain2+1 / focal-e5 / stronger, no-unit|0.315789|0.364137|60–107–153|
|TV0 e6 / stronger + forced clause|0.354430|0.331622|70–112–143|
|Matched2epoch / focal-e5, ordinary|0.303867|0.339583|55–94–158|
|e10 / lexical90 + DL10|0.359712|0.392932|75–129–138|
|Lexical projection only|0.344304|0.388318|68–114–145|
|Lexical native only|0.332494|0.373140|66–118–147|
|Native lexical+geometry meta, no DL|0.274510|0.372619|49–95–164|

Полный реестр всех108 bounded primary points: [CSV](v7-evidence/learning-wave3-complete/bounded-primary-C40.csv); все arms, counts и conditional CI: [аутентифицированный OOF JSON](v7-evidence/learning-wave3-complete/budget40-OOF.json).

### Та же winning arm: чувствительность к C-budget, не T-selected fallback

`gold-e6-tv0 / stack_native_stronger_inner_OOF / no_unit_merge` неизменна во всех3 строках. Primary selection использует только.40; .35/.38 показаны описательно. .38 — предпочтение лишь при равном C-F1, а не обязательный tighter cap.

|C-budget|SpanF1|actual OOF tokenFPR|span TP–FP–FN|
|---:|---:|---:|---|
|0.35|0.322034|0.250149|57–84–156|
|0.38|0.349206|0.290327|66–99–147|
|0.40|0.369231|0.313318|72–105–141|

Winning conditional95%CI: {"SpanF1": [0.3036649214659686, 0.43271767810026385], "tokenFPR": [0.2535175221060522, 0.3732990094055419]}. CI условен на сохранённые fits и C-policies; не включает model/arm-selection uncertainty.

### Недопустимые bounded witnesses — отдельно

|FULL5 arm|SpanF1 вне бюджета|actual tokenFPR|span TP–FP–FN|
|---|---:|---:|---|
|2+1 ordinary, primary C.40 → OOF overshoot|0.359102|0.434077|72–116–141|
|2+1 stronger, unrestricted|0.393382|0.690923|107–224–106|
|e6 ordinary/no-unit, unrestricted|0.388889|0.531845|91–164–122|

Полные [overshooting primary points](v7-evidence/learning-wave3-complete/overshooting-primary-C40.csv) и [unrestricted diagnostics](v7-evidence/learning-wave3-complete/unrestricted.csv) не входят в bounded winner, выбор ветки или VAL gate.

## Что дали отдельные рычаги

- **Gold epochs:** ordinary joint e8−e6 ΔF1=−.013076; e10−e6=−.061833. Больше эпох не дало монотонного улучшения. Лучший eligible e10 point — lexical90/DL10, .359712/.392932, не сильный самостоятельный DL результат.
- **Clause merge:** ordinary no-unit→forced clause: e6 .355795→.337950; e8 .344648→.346883; e10 .295890→.292135. У TV0 stronger: .369231→.354430. Принудительный clause не является общим улучшением.
- **TV0:** ordinary/no-unit e6 .355795→TV0 .328767 (хуже); при неизменном stronger/no-unit .287263→.369231 (лучше). Наблюдается взаимодействие representations/head, а не универсальная прибавка от histogram matching.
- **Pretrain2+1:** matched focal-e5 ordinary joint depth2 .303867/.339583→2+1 .359102/.434077: формальный рост F1 сопровождается выходом за actual-FPR бюджет. Лучшие eligible depth2 и2+1 aggregate points обе lexical-only .344304/.388318: это не свидетельство полезной прибавки DL depth. Uninterrupted3 здесь не измерялся.
- **Stronger stacking:** не универсален: e6/no-unit .355795→.287263; TV0/no-unit .328767→.369231. При регистрации wave4 гипотезой была комплементарность исключённых DL emissions при той же head capacity, а не уже измеренный gain. Последующий полный эксперимент ниже не показал улучшения.

## Выбранная ветка и wave4

**.369230769 < .372 ⇒ новая научная wave4 с новым рычагом**, не analysis-only. Порог полезности.372, цель.45+, контракт.50 при actualFPR≤.40 не пройдены. Wave3 VAL и held не открывались.

Новый рычаг: candidate-level A-inner-OOF fusion ранее завершённых representations. Два заранее фиксированных набора: **e6+TV0** и **e6+e8+e10+TV0**, каждый5fold, итого **10 parallel meta-jobs**, не10 повторных encoder fits. Lexical+geometry присутствуют один раз; head capacity равна wave3 stronger. Архитектура, исходные исключения encoder/lexical/IDF и evaluator не меняются. C-only калибровка, primary.40, .35/.38 только sensitivity. Сохранены previous-wave3 best, wave2 best, lexical-only и historical GBM controls.

**Фактическая wave4: [48473616784](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48473616784) @ `1fe690b0db7fa6835d63fccb055af6579ef2a7ed`**, dispatch выполнен один раз через существующий scientific launcher `stage=wave4-fusion`. Prepare job148903725053 завершился до meta fit: новый reader ошибочно требовал прямого равенства history-хешей вместо существующего CPU-handoff bridge. Ошибка подтверждена source-bound check annotation и исходным authenticated section report; исправлен только reader. Ни одного нового encoder update или meta fit в этом первом run нет. Frozen continuation-код не менялся. Следующий scientific run выполняет только оставшиеся10 meta jobs; это не повтор wave3.

**Завершённый scientific run: [48474256338](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48474256338) @ `9a391d68039df5a416ada95ec05e9bef29b22b5a`**, отправлен ровно один раз после исправления reader. Повторная raw-journal проверка фактически завершена и аутентифицирована; все10 meta-jobs успешно использовали те же завершённые base artifacts. **Все10 реальных meta-fits уже подтверждены** post-fit отчётами:240 iterations/head, own-A matrix SHA и head SHA; [фактические witnesses](v7-evidence/learning-wave4-fusion/ten-actual-meta-fits.json). Это не queued/running proof. Новых encoder optimizer updates0. **Полный OOF fusion уже завершён: обе5/5,551/213, missing=[]**. Итоги ниже. Это не заявление о уже измеренном выигрыше fusion. Авто-VAL допускается только для полного результата обеих5fold веток с победителем **SpanF1>.372 AND actual tokenFPR≤.40**; одна frozen configuration, без VAL-based выбора и без held.

Факты: [all jobs/artifacts](v7-evidence/learning-wave3-complete/all-jobs-and-artifacts.json), [80 schedules + engine-update1](v7-evidence/learning-wave3-complete/schedules-and-first-committed-engine-progress.json), [TV0 all20](v7-evidence/learning-wave3-complete/style-TV0-all20.json).


### Измеренный результат wave4 — FULL5, не только запуск

Run **[48474256338](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48474256338) завершён success**:12 successful jobs,19 skipped (17 других stages и2 закрытых VAL jobs),0 failed. Фактически одновременно исполнялись10 научных meta-jobs. Все10 heads обучены по240 итераций; encoder/lexical/IDF/pretrain fits повторно не запускались. Обе новые конфигурации имеют полные5fold551pairs/213spans.

|Wave4 / контроль, primary C.40|SpanF1 @ actual tokenFPR≤.40|actual tokenFPR|span TP–FP–FN|
|---|---:|---:|---|
|e6+TV0|0.303030|0.341890|60–123–153|
|e6+e8+e10+TV0|0.289017|0.244420|50–83–163|
|Сохранённый wave3 TV0 stronger/no-unit|0.369231|0.313318|72–105–141|
|Lexical projection only / unchanged|0.344304|0.388318|68–114–145|
|Lexical native only / unchanged|0.332494|0.373140|66–118–147|

Гипотеза о полезном приросте от этого fusion **не подтвердилась**: e6+TV0 относительно предыдущего V7 winner потерял12 TP и добавил18 FP (ΔF1=−.066200); four-view потерял22 TP и сократил22 FP (ΔF1=−.080213), но ухудшил recall/F1. Меньший FPR four-view сам по себе не улучшение. Это не доказывает отсутствие любой комплементарности, но конкретный заранее зафиксированный native-feature fusion не помог. Лексические controls воспроизвелись без изменений. Не делается причинный вывод об overfitting без отдельного измерения.

Лучший **новый** fusion-arm — e6+TV0 .303030/.341890; лучший сохранённый V7 candidate по-прежнему wave3 TV0 stronger/no-unit **.369231/.313318**,72–105–141. В wave4 .35/.38 sensitivity не использованы как T-selected fallback: основной budget остаётся.40. Полный [wave4 OOF](v7-evidence/learning-wave4-fusion/complete-OOF.json), [primary/sensitivity CSV](v7-evidence/learning-wave4-fusion/primary-and-sensitivity.csv), [все jobs/artifacts](v7-evidence/learning-wave4-fusion/all-jobs-and-artifacts.json).

Wave4 unrestricted, отдельно от bounded таблицы: e6+TV0 **.336634/.511384**,85–207–128; four-view **.335570/.654985**,100–283–113. Они не дают оснований для VAL.

**Итог: требуемая новая wave4 реально исполнена полностью. Порог .372 не пройден; VAL не запускался, held закрыт. Цель .45 и контракт .50@FPR≤.40 не достигнуты.**
