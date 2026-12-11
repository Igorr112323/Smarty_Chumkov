# V5 Part3 — условный recall и type-aware границы: без выигрыша

[CI47488751524](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47488751524), source `40cf4484ac28fb1245ab99acf78f73fed4ea487f`, artifact15919936891 (`selective-recall-candidate`,107970885B). Пререгистрация [#28/7433097710](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7433097710). Runner проверил завершённый Part2 fit/repeat/runtime receipt47485728162 до измерений Part3. Никакого нового обучения,blind-контроля или held.

## Что проверено

Четыре документально подтверждаемых cohort rules,2уровня строгости,delta .025/.05/.1/.2 только для **surviving below-cut** candidates. Если несколько условий сработали — max,не сумма. Исходные class cuts/precision removals не менялись.16subsets независимо лучших rule settings;9boundary mode/slack settings. На каждом backend53unique policy cells,всего106; отсутствие дополнительных ячеек означает дедупликацию одинаковых policy,а не отбрасывание проигравших результатов. Все плохие клетки сохранены. Это bounded search,не глобальный optimum всех сочетаний. Val выбирает,FPR≤.35 ограничивает финальный winner,dev только сообщает результат; прежнего quality/dev floor нет.

## Каждое условие: FN recovered / TP lost / FP added / FP removed

Ни в **одной** измеренной клетке не восстановлен gold FN. Таблица показывает moderate delta.2 как активную/агрессивную проверку,рядом лучший F1 данного правила. Указаны изменения координатных множеств FP,не только net FP. Strict/остальные delta и полные матрицы всех106политик опубликованы в CI receipt.

| Backend / rule | Затронуто val rows | FN recovered | TP lost | FP added | FP removed | F1 при moderate δ=.2 | Лучший F1 правила |
|---|---:|---:|---:|---:|---:|---:|---:|
|retained-ensemble / number_context|11|0|0|3|0|0.426229508|0.436974790|
|retained-ensemble / entity_lexical|5|0|0|3|0|0.426229508|0.436974790|
|retained-ensemble / operator_context|1|0|0|1|0|0.433333333|0.436974790|
|retained-ensemble / novel_clause|0|0|0|0|0|0.436974790|0.436974790|
|paired-positive / number_context|10|0|0|3|0|0.409836066|0.420168067|
|paired-positive / entity_lexical|5|0|0|3|0|0.409836066|0.420168067|
|paired-positive / operator_context|0|0|0|0|0|0.420168067|0.420168067|
|paired-positive / novel_clause|0|0|0|0|0|0.420168067|0.420168067|

- Numeric+context затронул11below-cut baseline rows (strict3),но добавлял только FP;entity+high lexical —5(strict0). Operator+alignment —1baseline row(strict0),только1FP. Novel-clause corroboration —0подходящих below-cut rows на обоих уровнях: **нельзя выдать неактивное правило за решённые8addition FN**. Это отрицательный результат заданных условий,а не доказательство,что любые будущие условия бесполезны.
- Лучшие изолированные rule cells на baseline и paired — no-op по координатам. Tie-break предпочёл исходный контроль без новых компонентов. Семантические правила не были подогнаны под ID/тексты acceptance; blanket cut reduction отсутствует.

## Локализация / IoU

Использовались только уже существующие scored candidate boundaries с тем же типом и достаточным risk.

| Backend / mode | Slack | FN recovered | TP lost | FP added | FP removed | F1 |
|---|---:|---:|---:|---:|---:|---:|
|retained-ensemble / clauses|0.0|0|0|3|3|0.436974790|
|retained-ensemble / clauses|0.05|0|0|7|7|0.436974790|
|retained-ensemble / clauses|0.1|0|0|10|10|0.436974790|
|retained-ensemble / typed-atoms|0.0|0|0|0|0|0.436974790|
|retained-ensemble / typed-atoms|0.05|0|0|0|0|0.436974790|
|retained-ensemble / typed-atoms|0.1|0|0|0|0|0.436974790|
|retained-ensemble / combined|0.0|0|0|3|3|0.436974790|
|retained-ensemble / combined|0.05|0|0|7|7|0.436974790|
|retained-ensemble / combined|0.1|0|0|10|10|0.436974790|
|paired-positive / clauses|0.0|0|0|3|3|0.420168067|
|paired-positive / clauses|0.05|0|0|6|6|0.420168067|
|paired-positive / clauses|0.1|0|0|9|9|0.420168067|
|paired-positive / typed-atoms|0.0|0|0|0|0|0.420168067|
|paired-positive / typed-atoms|0.05|0|0|0|0|0.420168067|
|paired-positive / typed-atoms|0.1|0|0|0|0|0.420168067|
|paired-positive / combined|0.0|0|0|3|3|0.420168067|
|paired-positive / combined|0.05|0|0|6|6|0.420168067|
|paired-positive / combined|0.1|0|0|9|9|0.420168067|

На baseline clause snapping увеличил exact-IoU predictions17→18,но ни одна граница не пересекла matcher threshold в пользу FN:4joint-selection FN остались.8overlap FP/36no-overlap FP не устранены; некоторые FP только переместились (3/7/10added и столько же removed),net FP не улучшился. Type-aware numeric/entity atom snapping не исправил ни одного FN. Выбирать такую косметику по exact-IoU вместо исходного SpanF1 было бы подменой критерия. Evaluator/token universe/inclusive coordinates остались прежними.

## Результат и текущая стоимость

| Backend | Span TP/FP/FN | F1 | Precision | Recall | TokenFPR | Dev old/multi |
|---|---|---:|---:|---:|---:|---|
|retained-ensemble|26/44/23|0.436974790|0.371428571|0.530612245|0.298403483|28/28 + 18/20|
|paired-positive|25/45/24|0.420168067|0.357142857|0.510204082|0.316400581|28/28 + 18/20|

Baseline stages:26matched/18below-type-cut/4joint-selection/1filtered; все49gold были raw-reachable. Никакой из18score-FN или4selection-FN не закрыт. Ни conditional rules,ни snapping не включены в выбранную policy. Actual val runtime каждого head точно повторил selected raw matrices. `all_pass` здесь — источник/учёт/паритет,а не выполненная цель качества.

Повторная timing-пара **того же fit**,после a0020eb every-call SHA/membership repair (не refit и не favorable-noise retry):

| Backend | Warm1k max | Cold50k | Warm50k max |
|---|---:|---:|---:|
|Retained baseline|0.055426271s|1.945707370s|0.317432591s|
|Same paired fit, every-call auxiliary SHA|0.260384727s|2.499700955s|0.399703497s|

Paired warm1k .260384727s и cold50k2.499700955s — FAIL; прежние stat-cache timings из Part2 не выдаются за стоимость исправленного runtime. Все6сценариев,5/1warm samples и оба набора gates сохранены в receipt.

**770CI regressions passed/0failed/0skipped**. Feature equality:154val+synthetic pairs/8900tokens/3525candidates,byte-exact reference/current digest `ab06fb4c15244acb38ac89490fbc1830078cad5d228d01485292ea7813face45`. Это same-run контроль определения признаков,не held.

## Решение после частей1–3

Лучший наблюдавшийся val SpanF1 остаётся **.4406779661016949** (native lexical); лучший learned ensemble **.4369747899159664**,recall .5306122448979592. Цели≥.46/target.48 и recall≥.58 не достигнуты;tokenFPR≤.35 соблюдается. В рамках этой кампании: **«точечные рычаги исчерпаны, рекомендуется кампания по данным»**. Это требуемое практическое решение по отрицательным экспериментам,не математическое доказательство глобального optimum.

План следующей отдельной кампании (не разрешение сейчас переписывать gold):

1. Независимая adjudication спорных gold zones/типов/границ двумя разметчиками и разрешение разногласий,с неизменённым исходным snapshot и протоколом правок. Не удалять неудобные FP и не подгонять gold по предсказаниям. Текущий val/held не менять ради результата.
2.5–10kTRAIN-only synthetic examples с SHA/provenance/лицензией donor,документально проверяемым entailment/error label,многообразием отрицания/модальности/времени/числового контекста/ролей и отдельными human-reviewed hard negatives. Нынешние overlap labels не равны такой NLI-разметке;126conflicts и неактивные selective cohorts — ограничения данных,не основания молча переписать labels.
3. Hard-negative mining только на TRAIN: сохранённые paraphrases,число в другом контексте,совпавшее имя при изменённых отношениях,ложная новизна. Дедупликация/conflict audit и donor-group isolation до fit. Новый независимый dev необходим из-за многократного использования150val/49spans.
4. Candidate generation пересмотреть при появлении подтверждённых новых gap-данных; сейчас49/49gold raw-reachable,поэтому бездумно расширять universe нет оснований. Отдельно проверять score discrimination,precision filtering и ranking/localization. Замороженный evaluator не менять.
5. Заранее зафиксировать объём/optimizer/threshold search/бюджет/критерии;held по-прежнему не открывать до новой явной заморозки и разрешённого acceptance. Никакого немедленного нового fit/gold rewrite этим планом не запускается.

Далее — заранее объявленная честная попытка runtime repair [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680); его результаты ещё не входят в этот Part3-вывод. Final combined freeze и единственный aggregate-only blind control — после неё. PR50 остаётся draft,merge/release #25 не выполнялись.

[Все106policies/матрицы/FN-FP transitions/IoU и обе current timing-series](model-session-v5-part3-ci.json).
