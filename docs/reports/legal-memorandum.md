# Юридический меморандум — технические границы профиля SpanVer

Этот документ фиксирует проверяемые технические показатели и ограничения их использования. Он не устанавливает действующее право по конкретному делу, не заменяет независимую юридическую экспертизу и не объявляет универсально очищенными права на исходные тексты. Ранее разрешённый ограниченный RusLawOD CI/TRAIN scope, оба notices и шесть исключений сохраняются без расширения.

## A7

### Рабочий токенный профиль продукта

**В измеренном FULL5 TRAIN OOF допустимая токенная точка существует:** frozen TV0/e6, исходные own-C budget0.40 policies, профиль `frozen-TV0-e6-C40-token-product-OOF-v1`.

|Показатель|Измеренное значение|
|---|---:|
|Token micro F1|**0.5525626637**|
|Actual tokenFPR|**0.3133184524**|
|Token TP / FP / FN / TN|**4431 / 4211 / 2965 / 9229**|
|Token-positive / token-negative denominators|7396 / 13440|
|OOF pairs / gold-spans / outer folds|551 / 213 / 5|
|SpanF1 той же конфигурации|0.3692307692|
|Answer-existence F1 / FPR той же конфигурации|0.5161290323 / 0.2275280899|

Тем самым выполнена **дополнительная продуктовая цель token F1≥0.50 при tokenFPR≤0.40** на указанной измеренной популяции. Для этой фиксации не подбирался новый threshold, не менялись разметка, модель, evaluator или знаменатели. Политики выбраны по исходным own-C, затем оценены по own-T; все пять исходных folds сохранены.

Источник: actual [wave5 closure49159935438](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49159935438), frozen control `wave3_best_frozen`, decoder arm `stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget`. Подробная идентичность artifact/model/head/policy по каждому fold: [`data/v7_working_token_product_profile.json`](../../data/v7_working_token_product_profile.json). Native report SHA256: `d778e33a665f4fd3bed8ab16cd9b0ec388bde7f8708901d8bccd3c675aa14c52`; decoded aggregate имеет иную сериализацию, не выдаваемую за исходные artifact bytes.

### Что допустимо и недопустимо выводить

- Допустимо: «На FULL5 TRAIN OOF найден и зафиксирован рабочий эмпирический токенный профиль с F1≈0.553 и долей ложноположительных gold-negative токенов≈0.313».
- **Не допустимо:** «точность юридического заключения55%», «ошибка каждого ответа31%», «вероятность истинности каждой цитаты», «подтверждённое качество VAL/held» или «гарантированный population-FPR≤.40». TokenFPR имеет конкретный denominator13440, это не ответная и не фрагментная FPR.
- SpanF1≈0.369 остаётся отдельным отрицательным по улучшению результатом; токенный профиль не превращает его в >0.372 и не даёт согласия на VAL. Старый формальный M2≥.58 и остальные протокольные release gates не переписываются.
- **Дословная цитата ≠ свободный пересказ.** Legal-ветвь проверяет fidelity к исходной цитате, а не актуальность нормы, правоприменение, полноту правового анализа или универсальную entailment-корректность. Профиль сам по себе не разрешает выдавать paraphrase за verbatim quotation.
- Автоматические rule/model/paraphrase gold-consistency checks — proxies для навигации ошибок. Они не являются human-human agreement, независимым человеческим подтверждением gold или доказанным потолком0.45–0.50. Ручной semantic/legal review не проводился.
- Reference F1≈0.694@FPR≈0.304, указанный пользователем, пока не аутентифицирован здесь по source/profile/metric scope; его уровень не угадывается. Он не приписывается данному frozen токенному профилю; фактические answer-метрики этой конфигурации приведены отдельно выше.

### Исполненный параллельный sweep и использование порога

Новая прямая команда отменила прежнее ожидание complete-wave6. Полный точный token/answer sweep выполнен **без обучения и model inference**, [run49176255194](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49176255194), attempt1, source`0b77a6928666095b2fa75ef42e7247cee60a4f35`, **SUCCESS**. [Новый scoped amendment](../protocol/v7-parallel-token-answer-amendment.md) сохраняет исходную пререгистрацию, frozen checks и все source identities; это не заявление о complete legal/self.

|Frozen-TV0/e6 режим|Token F1 / tokenFPR|Answer F1 / answer FPR|
|---|---:|---:|
|**Исходная официальная подпись**|**0.552562664 / 0.313318452**|0.516129032 / 0.227528090|
|Новый own-C **token** objective|0.549570648 / 0.348288690|0.525773196 / 0.255617978|
|Новый own-C **answer** objective|0.544584463 / **0.468005952**|0.566893424 / 0.339887640|
|Pooled TRAIN-development **token** objective|0.555228362 / 0.380580357|0.535000000 / 0.275280899|
|Pooled TRAIN-development **answer** objective|0.536493374 / **0.517931548**|0.571428571 / 0.393258427|

**Вывод по продуктовой задаче:** допустимая token-точка существует и при новом own-C выборе; официальная исходная подпись не заменена development-оптимумом. Answer-selected точки проходят только answer-budget — жирные значения выше показывают недопустимость этих же точек для token-budget .40. Лучший observed development answer среди4 профилей — lexical0.588983051@answerFPR0.387640449, но его tokenFPR0.568080357: это **не** token-профиль и не разрешение на VAL. Все4 honest-C answer-профиля проходят собственную цель; только frozen проходит новый honest-C token target. Mixed-base token.499115044 не округляется до успеха.

Полные кривые **и все точки при FPR≤.40** доступны без raw-текстов:

|Профиль|Все thresholds|Token≤.40 CSV|Answer≤.40 CSV|Графики token / answer|
|---|---|---|---|---|
|frozen-TV0-e6|[9106 CSV](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/all-thresholds.csv)|[315](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-all-FPR-le-0_40.csv)|[531](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-all-FPR-le-0_40.csv)|[token](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-F1-FPR.svg)|
|lexical-native-frozen|[7759 CSV](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/all-thresholds.csv)|[263](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-all-FPR-le-0_40.csv)|[445](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-all-FPR-le-0_40.csv)|[token](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-F1-FPR.svg)|
|mixed-gbm-small-base-boundary|[9932 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/all-thresholds.csv)|[316](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-all-FPR-le-0_40.csv)|[564](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[token](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-F1-FPR.svg)|
|mixed-gbm-base-boundary|[9874 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/all-thresholds.csv)|[309](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-all-FPR-le-0_40.csv)|[494](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[token](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-F1-FPR.svg)|

[Фактический отчёт](v7-parallel-token-answer-sweep-FULL5.md), [20 строк и raw counters](v7-evidence/parallel-token-answer-sweep/RESULTS.md), [unrounded thresholds/conditional CI/source policies](v7-evidence/parallel-token-answer-sweep/result.json), [authentication](v7-evidence/parallel-token-answer-sweep/authentication.json). Все4 native curve.json SHA восстановлены из aggregate counters; CSV/SVG сверены с CI manifest. Raw scores, sparse per-pair matrices, membership/журналы/C-locks и bootstrap draws остаются только в native artifact `16702620341` (90-day retention).

Выбор продуктового порога — отдельная легитимная задача. **Development-selected — не blind confirmation**, CI marginal/conditional на моделях и policies, не selection-corrected и не гарантия population-FPR. Исходные551/213 и denominators7396/13440,195/356 сохранены; sweep не меняет основной научный SpanF1-вердикт. Reference0.694@0.304 данным sweep не аутентифицирован.

Сборка/маршрутизация сохраняет идентичность исходных пяти models/heads/policies. Измерена исходная own-T allocation, а не произвольный document-hash production route. Новая full551 модель или произвольное смешивание fold policies не наследует данную OOF-метрику автоматически. **VAL — только после допустимого полного SpanF1 winner>0.372@actual tokenFPR≤.40 и новой прямой команды; held остаётся закрыт.**

**Итог ONE final wave6:** [terminal report](v7-wave6-final-terminal.md),
run49178696806/source`70788cc`, attempt1: mixed FULL5 .334177215/.358839050;
legal **TECHNICAL FAIL** на неизменённом общем XML size/count guard; self-training
**FAIL**, отсутствующие метрики не заменены нулями. Официальная токенная подпись
выше не меняется. Отдельная следующая волна [49180295461](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49180295461)
фактически завершила [анализ сохранённых FULL5 предсказаний](v7-wave7-error-navigation-FULL5.md),
не обучение:138/141 frozen FN имеют representable native candidate,81/105 FP на
clean answers. Это основание гипотез localization/hard negatives/clean gate,
не human review, не доказанный annotation ceiling и не разрешение на VAL/release.
