# V7 · исследование обучения span-detector на больших данных

**Статус: исследование продолжается; требуемые «полдня» не объявлены завершёнными.**
Первичные источники и их версии перечислены ниже; immutable аудиты вынесены
в отдельный provenance manifest. Это журнал выводов и инженерных решений,
не отчёт об измеренном качестве новой модели. Подготовка кода на authored fixtures
не означает генерацию большого корпуса, обучение, доступ к VAL или наличие GPU.

Связанные документы: [границы и этапы V7](../protocol/v7-deep-learning.md),
[проверенные upstream SHA и лицензии](../../data/v7_upstream_provenance.json),
[регистрация только подготовки данных](../../data/v7_data_preparation_plan.json).
Старый stage1 candidate-CE остаётся отдельным неизменяемым экспериментом.

## 1. Что действительно переносится из работ

### RAGTruth — естественные ошибки и явная граница задачи

Первичный источник: [Niu et al., 2401.00396v2, §§3–4](https://arxiv.org/html/2401.00396v2).
Таблица 2 содержит **2 965 источников, 17 790 ответов и 14 289 spans**.
Число «18k» — округление числа ответов, не число независимых документов
и не число spans. На один источник приходится шесть ответов. Указаны четыре
типа: явный/тонкий конфликт и явное/тонкое добавление неподкреплённых сведений.
Два аннотатора дали 91.8% agreement на уровне ответа и 78.8% на уровне spans;
это не доказательство безошибочной разметки.

**Переносим:**

- группировку всех ответов/контрфактов одного источника до любого split;
- отдельные случаи «значение есть в документе, но относится к другому объекту»;
- числа/даты, сущности, отрицания, неоправданные выводы, несколько ошибок;
- различение `unknown`, `false` и `true`: `null` не становится отрицанием;
- честное различение grounded support и истинности во внешнем мире.

`implicit_true` у RAGTruth — информация, которая может быть верной вне контекста,
но не подтверждается им. `due_to_null` обозначает специальную неоднозначность
интерпретации null. При будущем переносе надо заранее выбрать их обработку,
а не удалять неудобные категории после получения метрик.

**Правовой/данный барьер:** MIT репозитория не доказывает права на все тексты
MS MARCO, Yelp, CNN/DailyMail и recent news. Пока **не импортируем** корпус.
Если разрешения и изоляция будут подтверждены, адаптер обязан сохранить
source groups и один раз явно перевести координаты в inclusive Unicode.
Перевод английских ответов без новой разметки не сохраняет исходные spans.

### LettuceDetect v1 — самый прямой baseline, но другая span-метрика

Первичные источники: [Kovács & Recski, 2502.17125v1, §§3–5](https://arxiv.org/html/2502.17125v1),
[официальный репозиторий](https://github.com/KRLabsOrg/LettuceDetect).
Архитектура: ModernBERT-base/large + token head, context/question masked `-100`,
answer labels 0/1. В статье: 4096 tokens, AdamW `1e-5`, weight decay `.01`,
6 epochs, batch8, A100, dynamic padding; подряд идущие positives при `.5`
объединяются в spans.

**Ключевое ограничение сравнения:** 79.22% large — **example F1**.
58.93% large (55.44% base) — **character-overlap** span F1 по реализации авторов.
Наш evaluator делает однозначный matching при **IoU≥.5**. Ни одно число выше
не является нашим SpanF1; опубликованный GPU throughput не доказывает CPU gates.

**Переносим:** настоящий backward через encoder на token loss, explicit answer
mask по `sequence_ids` и `offset_mapping`, masked padding, последующий decoding
в исходный неизменённый ответ. **Не переносим слепо** head threshold `.5`,
выбор checkpoint по внешнему test F1 и предположение, что длина answer tokens
позволяет восстановить границу пары. В нашем token adapter граница задаётся
fast-tokenizer sequence IDs; число tokens само по себе недостаточно.

Четыре ранее vendored файла v1 уже покрыты `LICENSE-LETTUCEDETECT` и
`THIRD_PARTY.md` на старом upstream SHA; новый V7 generator/token code пишется
самостоятельно, без копирования новых upstream файлов.

### Luna — не спутать отсутствие evidence в окне с отсутствием в документе

Первичный источник: [Belyi et al., COLING Industry 2025, §§3–4](https://aclanthology.org/2025.coling-industry.34.pdf)
([arXiv v2](https://arxiv.org/abs/2406.00975)).
Это DeBERTa-v3-large с NLI initialization и shallow token classifier.
В статье описаны 75k train по пяти доменам, token CE, 3 epochs,
encoder LR `5e-6`, head LR `2e-5`. При chunking авторы меняют window-local
labels согласно доступному evidence; при inference берут **max support по
окнам для каждого answer token**, а не max hallucination.

**Переносим:** evidence-aware multi-window обучение/агрегацию и отдельный тест
«подтверждение осталось в другом окне». Варианты: документ/ответ помещается
целиком; либо MIL-support aggregation; либо маскирование токенов, для которых
нет window-local supervision. **Запрещено** просто обрезать supporting context
и продолжать считать все прежние negative tokens корректными training labels.
Максимум support также может маскировать противоречие случайным совпадением:
нужна своя OOF ablation, а не уверенность по статье.

Уточнение по [§4.2 первого полного описания](https://arxiv.org/html/2406.00975v1):
labels там получены преимущественно на уровне **предложений**, не минимальных
подстрок. Весь partially supported sentence помечается unsupported; «generally
supported» transitional text и честный отказ из-за нехватки информации считается
supported во всех окнах. NLI head из3классов переносится к token positions:
учат entailment против contradiction и выводят entailment probability. Поэтому
нельзя импортировать их sentence-wide labels как будто это минимальные gold
spans нашего IoU evaluator. Переносим evidence-window механизм/идею NLI
initialization; не смешиваем scope меток с точностью native токенного head.

Не импортируем неустановленные по лицензии Luna weights/data. 440M параметров
и float embeddings означают, что nominal int8 не гарантирует 530000000 bytes;
этот путь — резервная идея, не замена основной RuModernBERT-base ставки.

### DeBERTa / mDeBERTa — token pretraining не равно grounded span supervision

Первичные источники: [DeBERTa, 2006.03654v6, §§2–3.1](https://arxiv.org/html/2006.03654v6),
[DeBERTaV3, 2111.09543v2, §§3.2/4.2, Table6](https://arxiv.org/html/2111.09543v2).
Disentangled attention разделяет content/relative-position representations;
content-to-content, content-to-position и position-to-content — не новая
гарантия минимальных error spans. В V3 replaced-token detection заменяет MLM;
GDES останавливает discriminator gradient в generator embedding и сохраняет
отдельную обучаемую поправку. Это **pretraining objective**, не доказательство,
что замена числа в ответе уже умеет проверяться по grounding context.

Table6 действительно включает русский: zero-shot XNLI accuracy mDeBERTa-base
80.8 против78.1 у XLM-R-base; average79.8 против76.2 по15языкам. Это **XNLI
accuracy**, не hallucination token/span F1 и не сравнение с RuModernBERT на нашем
gold. Нужны те же answer-only labels, реальные source folds и frozen evaluation.

**Бюджетная развилка:** §4.2 использует250k SentencePiece vocabulary, hidden768.
Если embeddings остаются fp32 при обычном Linear-only int8, одна таблица
`250000×768×4 = 768000000 bytes` уже больше530000000. Это аналитический расчёт
по заявленной архитектуре, **не измерение экспортированного bundle**. Поэтому
предлагать mDeBERTa/XLM-R как автоматически допустимую int8 замену нельзя:
сначала проверенный embedding quantization/vocabulary-distillation путь,
реальные graph bytes, offline parity и качество. Основная ставка остаётся
RuModernBERT-base; NLI initialization — отдельная будущая hypothesis.

[Дополнительный immutable rights audit](../../data/v7_additional_research_provenance.json):
`microsoft/DeBERTa@4d7fe0bd4fb3c7d4f4005a7cafabde9800372098`, LICENSE содержитMIT.
Это разрешение на repository code, **не** проверка licenses каждого model/data
artifact. Ни нового upstream source в product, ни весов/корпуса не импортировано.

### FActScore — атомы для проверки генератора, не готовые span labels

Первичные источники: [Min et al., 2305.14251v2](https://arxiv.org/abs/2305.14251),
[официальный код](https://github.com/shmsw25/FActScore).
Метрика оценивает долю поддержанных атомарных фактов; она не выдаёт автоматически
границы ошибочной подстроки исходного ответа и не равна grounded SpanF1.

**Переносим:** typed atomic fact graph в генераторе и отдельную проверку каждого
claim. Для синтетических записей выводится видимый контекст из известного мира;
каждый answer claim сравнивается с правильным **subject + field**, не с bag of
values. Внешние знания/биографии не подменяют ground truth нашей задачи.
Репозиторий MIT; API-вызовы, база Wikipedia и лицензии их текстов — отдельный
scope. Внешнего FActScore judge и платных запросов здесь нет.

В [§4.2/Table3 и Appendix B.2](https://arxiv.org/html/2305.14251v2) важно, что
разрекламированные «<2% error» относятся к **ошибке агрегированного FActScore
системы**, не к ≤2% ошибок отдельных claims и тем более character boundaries.
В Table2 авторы показывают subject-relation confusion, temporal errors,
subjectivity и противоречивую Wikipedia. Поэтому мы не используем агрегатный
judge score как сертификат нового synthetic sample. Отдельно проверяем facts,
исходные spans, coverage и источник подтверждения. Поздние ошибки в длинном
ответе должны входить в position diagnostics, а не теряться при truncation.

### AlignScore — diverse alignment pretraining, не span teacher из коробки

Первичные источники: [Zha et al., 2305.16739](https://arxiv.org/abs/2305.16739),
[официальный репозиторий](https://github.com/yuh-zha/AlignScore).
По [primary ACL paper, §§3–4](https://aclanthology.org/2023.acl-long.634.pdf):
4.7M примеров из15datasets/семи задач: NLI, QA, paraphrase, fact verification,
retrieval, similarity, summarization; cap500k/dataset,3epochs,batch32.
Архитектура — sharedRoBERTa **CLS + три task heads** (3-wayCE, binaryCE, MSE),
не native minimal-span token supervision. Inference делит context по sentence
boundaries примерно на350tokens, для каждого claim sentence берёт max support
по chunks, затем mean по claim sentences. Разнообразие связей support/refute
важнее одного словаря подстановок, но chunk aggregation не доказывает
полного multi-hop support или минимальных границ.

**Переносим:** контекстные hard negatives и разные формы одного отношения;
в будущем — отдельный auxiliary alignment loss, если токенный baseline
не переносится на gold. Sentence score не растягивается в gold span и не
становится без проверки semantic oracle. Код MIT, но все constituent datasets
и checkpoints требуют отдельного review; 355M nominal params сами по себе
не гарантируют weight budget.

### MiniCheck — контрастная синтетика и пределы «known truth»

Первичные источники: [Tang et al., 2404.10774v2, §§3, A.3](https://arxiv.org/html/2404.10774),
[официальный репозиторий](https://github.com/Liyan06/MiniCheck).
В таблице 1 **7076 C2D + 7319 D2C = 14395 synthetic examples**;
для DeBERTa/FT5 добавлены 21k selected hard ANLI, итого округлённо 35k.
C2D требует составить факт из двух предложений, затем убрать необходимое
подтверждение. D2C добавляет естественные документы и cross-chunk negatives.
Сами авторы пишут, что удаление supporting sentence **вероятно**, а не
логически гарантированно, убирает support: информация бывает дублирована.

Подробная проверка [Appendix A.1–A.3, F–G](https://arxiv.org/html/2404.10774v2)
даёт три практически важных ограничения, которые теряются в кратком abstract:

1. Три автора независимо, без автоматических labels, разметили по **40** примеров
   C2D/D2C; Fleiss κ **.51/.70**. После adjudication автоматические labels
   совпали с их consensus лишь в **80%/78%**. Это маленькое, авторское, не
   универсальное исследование — и уж точно не zero-noise guarantee.
2. В ablation Table6 average balanced accuracy full `.747`, без C2D `.727`,
   без D2C `.715`, без обоих `.599`. Эти **BAcc**, не SpanF1 и не наша оценка.
   Figure5: упрощённая «сделай unsupported summary» D2C-Simp даёт хуже chance
   на held-out C2D. Одного большого числа правдоподобных подстановок мало:
   нужны многосоставные факты, necessary-support tests и cross-family перенос.
3. Appendix G: сначала2epochs без D2C, затем1epoch на7k D2C с LR `1e-5`;
   authors сообщают лучший результат, чем all-at-once mixture. Их объяснение —
   восстановление естественного распределения контекста в конце. Это
   мотивирует наш synthetic→gold curriculum, **не доказывает** его gain.

При C2D non-support generation **53%** документов всё ещё поддерживали claim и
были отвергнуты entailment check (Appendix D, Data Rejection Rate). Проверка «мы удалили предложение»
без residual-support контроля неприемлема. Наш typed renderer решает только
более узкую конструктивную задачу; на natural language нужна отдельная проверка.

**Переносим сейчас:** один answer с двумя контекстами, где ровно определённые
claims меняют support; несколько фактов в одной строке; помехи с теми же
значениями у другого subject; построение exact offsets в момент рендеринга.

**Не называем zero-noise на основании offsets.** Координаты гарантируются
конструкцией; semantic consistency проверяется typed truth table, контролем
renderer и отдельным sample review **до training**. Качество естественного
языка/границ вне конструктивного мира всё равно не доказано. Генератор,
который удаляет произвольное предложение и объявляет все его слова ошибкой,
не принимается.

Лицензии различаются: repository code **Apache-2.0**, а
[C2D/D2C dataset card@1f698000](https://huggingface.co/datasets/lytang/C2D-and-D2C-MiniCheck/blob/1f698000d2f0e39c6830c74d66f793c02a1d9259/README.md)
объявляет **MIT**. Это не разрешение на произвольную агрегацию чужих текстов.
[LLM-AggreFact card@981dfd0b](https://huggingface.co/datasets/lytang/LLM-AggreFact/blob/981dfd0bd8e58e7238a9ab92b2e6ea44bce918e4/README.md)
содержит **CC-BY-ND-4.0** и **прямо запрещает pretraining/fine-tuning на benchmark**.
Поэтому этот benchmark не входит в training ни как weak teacher, ни как
«добавочные 60k». Card также предупреждает: в benchmark validation входит
конверсия RAGTruth training subset — разные названия репозиториев не гарантируют
независимость данных. Карточки проверены как правовые метаданные; bulk
training/evaluation payloads/weights не скачивались, preview rows из поиска
в training/generator не использованы. Pinned README revision фиксирует карточку,
**не** полный проверенный immutable revision всех underlying dataset files.

### Multilingual successors 2025–2026 — резерв, не основание чужими F1 закрыть ТЗ

[2502.17125v1](https://arxiv.org/html/2502.17125v1) — основной простой baseline.
Более поздняя работа [2607.00895v1, §§4–6](https://arxiv.org/html/2607.00895v1)
описывает mmBERT-base307M token detector и unified multi-source data. Для
mmBERT указаны 8192 tokens, batch8×accum4, LR `1e-5`, 3 epochs, answer-only loss.
В общей таблице character-overlap F1 `.642`, но на RAGTruth slice `.528`.
Это другие источники, splits, train size и метрика; aggregate не обещает
улучшение на нашем русском gold551. Авторы также находили неверные spans
после synthetic injection при отдельном review: constructive edit ≠ безошибочная
семантическая аннотация.

**Резерв:** разрешённый train-only RAGTruth_en → XLM-R/mmBERT token head →
русская синтетика → gold. Сначала immutable revision + code/model/data licenses,
потом реальные exported bytes. Большой multilingual vocabulary оставляет много
float embedding bytes при Linear-only int8. Не стартуем англоязычный transfer
до этого барьера и не выдаём sequence-level MiniCheck labels за span labels.
Данные PsiloQA/MultiWikiQHalluA пока остаются leads, не admitted inputs.

### PsiloQA — масштабируемый span transfer с явными языковыми/semantic gaps

Первичные источники: [Rykov et al., 2510.04849v1, §§3–5, Appendix A/C](https://arxiv.org/html/2510.04849v1),
[dataset card@375c3321](https://huggingface.co/datasets/s-nlp/PsiloQA/blob/375c3321b8331a689d664f77eb2753c6cdb17159/README.md),
[repository README@95233aef](https://github.com/s-nlp/PsiloQA/blob/95233aefcfbdfc2b0876ffc7d45729d7fc69bd2d/README.md).
Это **63792 train / 3355 validation / 2897 test**,14языков. В перечисленных
языках **нет русского**; пример CLI `--language ru` означает возможность новой
генерации, не наличие выпущенного русского train. Заявленные span IoU/AP —
character-set metrics, не matched-span IoU≥.5 F1.

Pipeline генерирует Wikipedia-based QA, затем ответы24LLM без исходного контекста,
GPT-4o выделяет inconsistency spans и выполняется фильтрация. Исследование
качества —100английских test примеров/3аннотатора: human pairwise IoU `.768`,
GPT-4o vs human union IoU `.710`; это **не80% универсальной accuracy** и не
независимая сертификация русского переноса. Training sixepochs/LR1e-5/batch8/
WD.01; reported инфраструктура2×A100/около50GPUh относится к их экспериментам,
а не к нашей доступной квоте. Нельзя приписывать весь compute одному fit.

**Отличие задачи:** Appendix G просит не помечать нерелевантный вопросу текст,
если он не противоречит passage; supported golden answer участвует в annotation.
Наш inference не имеет golden answer, а input-only pair checker обязан ловить
unsupported invention по своей спецификации. Поэтому card «token classification»
не делает labels автоматически совместимыми. Проверять отдельно incomplete
questions, extra claims, refusal policy и source-page duplicate families.

**Переносим как идеи:** natural-error+constructed-error mixture, языковую
adaptation в конце, filtering качества QA, immutable article-source grouping,
проверку исходного неизменённого текста при снятии annotation tags. До отдельного
правового/identity/label review **не импортируем** выпущенный train. Dataset
объявлен CC-BY-4.0; на полном metadata tree repository SHA95233aef не найдено
LICENSE/COPYING/NOTICE, GitHub `license:null`. Это не permissive code grant:
код не копируем, API-генерацию не запускаем. Wikipedia text rights/attribution
проверяются отдельно от dataset card и кода.

### SHAM-Bench — измеренный риск prior/domain shift, не новый training pool

Первичный источник: [Huang & Lane, 2610.27370v1, §§3–5](https://arxiv.org/html/2610.27370).
Benchmark объединяет6461test examples/6tasks, сообщает, что тонкие unsupported
claims и noisy boundaries остаются трудны. В Table2 у PsiloQA-ModernBERT
span-F1 `.072` на context-QA и `.089` на data-to-text против `.338` на open-QA;
LettuceDetect-large `.833` context-QA против `.198` open-biography. Это их
собственный metric/protocol, не наш контракт. Результаты **не** подтверждают
перенос высокой in-domain метрики на другую task prevalence.

Практическое следствие для V7: balanced50/50 counterfactual curriculum полезен
для обучения support, но его positive prior не задаёт gold deployment prior.
Нужны gold adaptation, component calibration, clean-example FP breakdown и
поиск ошибок по domain/type/length. Не «чинить» FPR по final VAL. Весь этот
benchmark остаётся только литературным evidence; нет его download, fit или
переквалификации test set в дополнительные training examples.

## 2. Losses и heads: измеримая лестница, а не комбинаторный search

| Приоритет | Механизм | Когда имеет смысл | Проверка/цена |
|---|---|---|---|
|1|Binary token CE, full encoder fine-tuning|Базовая локализация после 24k synthetic TRAIN|Gradient/parameter-change tests; gold OOF; calibrated probabilities|
|2|Focal `-(1-p_t)^γ log p_t`, γ2 против γ0|Много лёгких negative tokens подавляют редкие errors|Сопоставимые batches/epochs, calibration отдельно; шумные hard labels могут получить больший вес|
|3|Auxiliary start/end BCE + token CE|OOF находит правильную область, но ошибается на границах|Boundary MAE/IoU distribution и contract F1, а не только token F1|
|4|BIO + linear-chain CRF|Фрагментация внутри правильного многотокенного span|Masked answer-only chain; learnable transitions; latency O(TK²), calibration после CRF|
|5|Span pooling / start-end scorer|Остались длинные или составные ошибочные фразы|Не сводить к старому CLS candidate verifier; учитывать proposal recall и quadratic costs|
|6|Alignment auxiliary / multi-window support MIL|Support retrieval, paraphrase и длинный контекст — измеренный bottleneck|Context coverage, all-window accounting, no gold-guided retrieval at inference|

**Focal:** [Lin et al., 1708.02002v2, §3](https://arxiv.org/html/1708.02002v2)
задаёт `γ≥0`, γ0 возвращает CE. Это loss из object detection; его пользу для
наших text spans надо измерить. Он не исправляет шум автоматически, наоборот,
усиливает hard errors и требует отдельной probability calibration. В первичной
работе прямо сказано: focal выполняет **противоположную robust-loss роль**, не
подавляет outliers. [Charoenphakdee et al., CVPR2021, Thm3/5/11](https://openaccess.thecvf.com/content/CVPR2021/papers/Charoenphakdee_On_Focal_Loss_for_Class-Posterior_Probability_Estimation_A_Theoretical_Perspective_CVPR_2021_paper.pdf)
доказывают classification calibration, но **не strict properness при γ>0**.
Bayes-optimal decision rule не делает raw softmax calibrated probability;
теоретическое восстановление posterior относится к истинному focal-risk
minimizer, не гарантирует устранение finite-sample/domain/quantization errors.
Поэтому `.5` не переносится из чужого head и OOF calibration остаётся отдельной.

**CRF:** применим обычный CRF на contextual answer emissions
([Lample et al., 1603.01360v3, §2.2](https://arxiv.org/html/1603.01360v3)).
Ему **не нужны** hidden states генератора исходного ответа. Работы о CRF по
внутренним состояниям LLM — иная задача; отсутствие этих состояний у нас
не делает обычный encoder-CRF невозможным. Бинарная цепочка с одним positive
состоянием не задаёт BIO-boundaries; нужен явно зарегистрированный tag set.

**Boundary:** [SpanBERT, 1907.10529v3, §3.2](https://arxiv.org/html/1907.10529v3)
учит восстанавливать **masked span** по внешним boundary representations.
Это **не** supervised start/end loss на hallucination gold. Новая start/end
auxiliary head будет нашей адаптацией идеи, а не заявлением «реализован SBO».
Лицензия проверенного SpanBERT repository — **CC-BY-NC-4.0** (GitHub API
показывает NOASSERTION); файлы не копируем и веса не включаем в permissive bundle.

**Span scoring:** [GlobalPointer, 2208.03054v1](https://arxiv.org/html/2208.03054v1)
моделирует пары start/end и imbalance. Идея полезна для локальных bounded spans,
но полный T×T scorer недопустимо наивно запускать для 2M-character answer.
По [§§3.2–3.4](https://arxiv.org/html/2208.03054v1) score типаα — bilinear
`q_i^T R_(j-i) k_j`; loss — сумма `log(1+Σexp(-s_positive))` и
`log(1+Σexp(s_negative))`, а не CE по каждому токену. EfficientGP уменьшает
**параметры** type heads shared extraction + lightweight classification, но не
убирает саму quadratic span grid. Нулевой author threshold не является нашей
probability calibration. Для первого curriculum остаётся tokenCE; если gold OOF
покажет именно adjacent-span/boundary bottleneck — сравнить bounded start/end
или BIO head внутри inner selection. Прежде чем добавлять span scorer, надо
зарегистрировать windowing, границы межоконных spans и стоимость. Код/тексты
из NC/ND работы не заимствуются.

### Практические transfer counterexamples, не изменение метрик

Написана отдельная [authored window/boundary механика](../protocol/v7-window-mechanics.md)
с полным context×answer cross product и label-independent answer ownership.
Min hallucination log-odds по context windows соответствует max support;
whole-document labels используются один раз на bag, не навешиваются на каждое
окно без evidence. Ни cross-window multi-hop reasoning, ни спонтанная поддержка
так не решены; costs учитывают ВСЕ windows/tokens. Численные бюджеты/fit ещё
не sealed. Их authored CI отдельно завершился **55PASS/0fail/error/skip**,
run47683170224@c4ab235, [receipt](../../data/v7_window_mechanics_fixtures_receipt.json).
Это проверка механики, не pretrained/task acceptance.

Два authored случая вскрывают отдельную проблему переноса objectives:
`12 34` с двумя gold spans превращается бинарным token oracle в одну полосу,
IoU .4 с каждым gold; token F1=1 не означает contract SpanF1. У `x12y` inner
span `12` endpoint-based whitespace token coverage отличается от subword
any-overlap. Эти fixtures используют исходный evaluator, не исправляют его
задним числом и не подбирают outputs для обхода FPR. После допуска данных
нужны настоящие fit-local boundary/coverage distributions, а не перенос чужой
character-overlap метрики. Новый head допускается только после measured gain.

## 3. Данные: защищаем смысл, не только координаты

Первый оригинальный генератор: typed fictional records в восьми доменах,
шесть error arms, разные styles/difficulty/positions. Это контролируемый
curriculum, **не 24k независимых естественных LLM ошибок**.

- 2000 training source worlds × 6 arms × 2 support states = **24000 TRAIN**.
- Отдельные 200 worlds = **2400 synthetic-development**, не contractual VAL.
- Положительный и supported-counterfactual варианты имеют **один и тот же
  ответ**. Меняется контекст; ответ-only shortcut не может правильно решить
  обе строки. Все 12 строк одного world группируются вместе.
- В context присутствуют distractor records с теми же числами/именами, но
  другой связью subject→field. Value presence не считается entailment.
- В `omission` удаляется отрицание, делающее **оставшуюся** положительную
  фразу ложной. Обычное отсутствие несущественного факта в ответе — только
  coverage metadata, **без выдуманного нулевого span** и без ложной positive label.
- Список spans строится append-only одновременно с текстом; нет `.find()`
  первого совпадения, clipping, перевода byte offsets или post-hoc relocation.
- Сохраняются latent facts, answer claims, mutation kind, source group,
  renderer version и точные срезы. Эти поля запрещены в model input.

Проверки before-training: verbatim+inclusive bounds; отсутствие overlaps и
conflicting identical inputs; counterfactual balance; семантические assertions
по **всем** claims, не только edited; protected opaque fingerprints; отдельный
blinded sample из 96 строк (8 domains×6 arms×2 support states), его review/key
и решение admission. Same-assistant review честно называется машинным review,
не human annotation, independent validation accuracy или κ. Систематический
semantic failure останавливает admission целой версии генератора.

Риски, которые sample не устраняет: language/template coverage, shortcut через
формат источника, разница noisy gold vs конструктивная минимальная граница,
unsupported vs contradicted, слишком чистый стиль и недостаток paraphrases.
Поэтому обязательна gold adaptation и diagnostics по error/domain/boundaries.
Рост к 50k — после проверки diversity и измерения throughput, а не умножение
одной ошибки в шаблоне на 50k.

## 4. Основная модель и практический compute budget

Основная ставка — **RuModernBERT-base token classifier с full-encoder backward**;
small — быстрый инженерный цикл. [RuModernBERT card](https://huggingface.co/deepvk/RuModernBERT-base)
описывает 35M/150M варианты и patched-tokenizer. Эта ветка изменяет также
embeddings для исправленных русских букв, не только tokenizer configuration.
Новые загрузки обязаны использовать immutable SHA; ранее проверенные stage1
revisions остаются метаданными provisioning, но не новыми V7 checkpoints.
Card отдельно указывает шесть patched букв **а,е,и,н,о,т**: использованы unused
vocabulary slots, новые embeddings инициализировались uppercase embeddings с
шумом1e-3. Нельзя смешать main weights с patched tokenizer или «починить» текст
ручной нормализацией букв с изменением original answer/offsets.
`trust_remote_code=False`, safetensors, fail closed на missing encoder tensors.

Предлагаемый стартовый curriculum (numerical plan ещё **не sealed**):
1. full encoder synthetic pretraining, 2 полных epoch на 24k TRAIN;
2. gold-only-fit-part adaptation, 3 epoch, high gold weight при фиксированном
   synthetic replay; все gold calib/outer components исключены;
3. export реального int8 runtime;
4. только после этого meta fit/calibration и frozen decoding.

При effective batch16 один проход 24k — **1500 optimizer steps**, два — 3000,
не «несколько сотен». Gradient accumulation уменьшает memory, но **не** число
обработанных tokens и не CPU FLOPs. Двадцать gold fits для 5 outer×(3 inner+1)
добавляются отдельно; duplicate synthetic pretraining/refits нельзя спрятать
в одной строке «OOF». Если окно разрезает длинный ответ, учёт ведётся по
**окнам и tokens**, а не только исходным парам.

До этих задач нужен CI-only corpus-free throughput pilot на реальном encoder:
fixed synthetic IDs, несколько length buckets, warmup отдельно, measured
forward+backward/step, peak RSS и wall time. Оценка total time = число фактических
microbatches × измеренное время плюс download/export/IO, с запасом. На 2-core
runner нельзя честно обещать полные base epochs до такого измерения. Checkpoint
resume сохраняет optimizer/scheduler/RNG/sample cursor; это продолжение одного
fit, не favorable restart и не смена seeds.

### Реальный CPU pilot002 и следующая bounded-memory гипотеза

После сохранённого отрицательного001 выполнен отдельный technical002,
**47683498608@c4ab235, attempt1SUCCESS**, оба slots. [Полный отчёт и raw links](../reports/v7-engineering-002.md).
Mean full step при2×512 — small1.791613s/base9.843948s; trainable params
34392194/149015810; first/last/token head gradients/parameter changes подтверждены.
Это20optimizer steps на fabricated IDs, **не** эпохи synthetic/gold.

All-context × all-answer MIL нельзя бездумно обучать, удерживая все window
graphs base в RAM. Новая authored hypothesis: no-grad full coverage → min-logit
first-winner per original answer token → exact-RNG recomputation только окон,
получивших gradient. Это та же piecewise min derivative, но с дополнительным
forward compute; не предлог исключить «дорогие» context windows.
[PyTorch2.6 checkpoint notes/warnings](https://docs.pytorch.org/docs/2.6/checkpoint.html)
объясняют необходимость replay RNG и риск stateful/global-variable расхождения.
Наш новый streaming код не копирует PyTorch checkpoint implementation и сначала
ограничен stateless CPUfp32; CUDA/autocast/stateful modules не обещаются.
Сравниваются whole-graph loss/every-gradient/optimizer-step/global-RNG, включая
random tiny-native ModernBERT. Этот authored scope теперь проверен:
**47685760430@1683d26, attempt1SUCCESS53PASS/0fail/error/skip**,
[receipt](../../data/v7_integrity_fixtures_receipt.json). Это не измерение RAM/
throughput на pretrained/task windows. [Отдельная registration](../protocol/v7-integrity.md),
без task-training authority.

### Законные бесплатные GPU: документация ≠ выданный ресурс

- [Google Colab FAQ](https://research.google.com/colaboratory/faq.html): free GPU
  не гарантированы; limits динамические; notebooks максимум 12h в зависимости
  от availability/usage. Запрещены multiple accounts для обхода квот, free-tier
  remote-control SSH и distributed workers. **Не планируем** self-hosted CI
  runner на free Colab. Возможен обычный пользовательский notebook только с
  отдельно согласованным отступлением от действующего CI-only режима.
- [Kaggle official GPU guide](https://www.kaggle.com/docs/efficient-gpu-usage):
  описывает quota 30h/week или иногда выше; фактический остаток надо увидеть в
  аккаунте. GPU выключать вне GPU workloads, не плодить duplicate sessions.
  Это потенциальная notebook/batch площадка, не уже подключённый runner.
- [AWS Studio Lab overview](https://docs.aws.amazon.com/sagemaker/latest/dg/studio-lab-overview.html):
  сервис **закрыт для новых пользователей**; existing users: up to4GPUh/day,
  15GB storage/16GB RAM, availability не гарантируется. Нельзя предлагать
  регистрацию нового аккаунта как уже доступный план.

- [GitHub larger runners — official feature/billing scope](https://docs.github.com/en/actions/concepts/runners/larger-runners):
  GPU-powered runners относятся к larger runners, доступны организациям/
  enterprise наTeam/EnterpriseCloud; public-repository usage тоже per-minute
  billed. Это не бесплатный стандартный`ubuntu-22.04` GPU, который можно
  включить одной заменой`runs-on`. Runner/account provisioning не проверялся,
  никаких billing/permission probes не выполнялось. Документация сама по себе
  не устанавливает наличие runner у этого repository.

В этом окружении внешние GPU/аккаунты не подключены и compute не забронирован.
Не отправляем protected gold на стороннюю площадку, не обходим квоты/географию
и не просим credentials в чате. Доступная доказанная площадка — текущий CI;
сначала измеряем её реальные возможности. Увеличение compute/новый runner
оформляется отдельно с provenance и теми же frozen inputs.

## 5. Ensemble и calibration: не повторять disjoint-transfer failure

Старое найденное F1≈.395 — development максимум уже выбранного scalar path;
это не независимая точка отсчёта для нового selection. Старые scores нельзя
дать meta-модели как будто они independent inner OOF.

Нужен nested document/source-component split. Для каждого outer fold:

1. В outer-training отдельно выделить calibration components **C**; ни encoder,
   ни lexical, ни scaler/meta не обучаются по C.
2. На оставшихся **A** получить inner OOF predictions обоих base learners.
   Их preprocessing/statistics/negative sampling также fit-local.
3. Meta обучается по inner OOF, не по in-sample base scores.
4. Base learners, переобученные только на A, дают predictions C и outer.
   Никакого дообучения по C после калибровки.
5. Threshold/policy выбирается на C по заранее описанному conservative rule;
   outer используется **один раз** для оценки, не для следующей подгонки cut.

Refit-A scores и inner-OOF scores имеют различие training size; это отдельный
stacking distribution-shift diagnostic, а не волшебно устранённая проблема.
Если несколько architectures/losses сравниваются внутри одной итерации,
их выбор тоже должен быть **внутри** inner loop; иначе outer-F1 раскрывается
как selection-optimistic. Более дешёвый первый цикл — один зарегистрированный
CE architecture; focal/CRF — следующая диагностически мотивированная итерация.

Целимся в **реализованный outer tokenFPR≤.35**, оставляя margin до contractual
.40, а не обещаем budget из calibration автоматически. На C нужны count-based
raw matrices, class/domain/component sizes и uncertainty; в отчёте сохраняются
все outer violations. [NP umbrella algorithm](https://www.science.org/doi/10.1126/sciadv.aao1659)
и [non-splitting discussion](https://jmlr.org/papers/volume25/22-0795/22-0795.pdf)
подчёркивают независимость calibration score sample. Наши tokens внутри одного
документа **не i.i.d.**, поэтому нельзя применить token-binomial bound и заявить
строгую document-level гарантию. Primary CIs/diagnostics — source-component
resampling; конечная guarantee остаётся ограниченной, проверяемой на outer.

## 6. Скорость — отдельный неизменённый hard gate

Источник: `docs/protocol.md` §9/9.1, `tools/benchmark_protocol.py`,
[checklist](../protocol/speed-gate-checklist.md). В V7 не меняются timer,
scenarios, warm max samples и cold worker semantics:
**1k≤.03s; cold50k≤1s; все2M≤60s** (и сохранение остальных исходных gates).

[ONNX Runtime quantization guide](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)
описывает dynamic activation overhead, lossy quantization, CPU-specific
instructions и необходимость реального измерения. Int8 не гарантирует ускорение.
Сначала exporter compatibility на native ModernBERT/RoPE/local attention;
потом operator coverage + strict offline reload + parity; только затем end-to-end
model-mode timing с полной токенизацией/retrieval/decoding.
[ONNX quantization documentation](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)
дополнительно различает dynamic overhead и offline static calibration, рекомендует
для transformers dynamic, но предупреждает о U8S8 saturation на AVX2/AVX512,
разных CPU instruction sets и медленном S8S8 QOperator на x86. Никакой выбор
int8-формата не принимается по красивому размеру файла: нужны реальные операторные
counts, pinned hardware/options и logit/probability/OOF quality deltas.
[PyTorch2.6 tracing guidance](https://docs.pytorch.org/docs/2.6/onnx_torchscript.html)
требует учитывать, что Python-ветвления и built-in integer/NumPy conversions
могут заморозиться при tracing; один успешный shape недостаточен. Корпус-free
pilot отдельно проверяет dynamic batch/length, local-attention masks, padding
и отдельную offline ORT session. Это ещё не trained-model quality или latency
приёмка. Optimize/fuse,
bucketed batching и immutable resource reuse допустимы. Ответы пользователей
между запросами не кешируются; cold SHA/load/первый запрос не вычитаются.

Реальная сумма необходимых inference weights **≤530000000 bytes**. Token head
вместо CLS не отменяет float embeddings/norms. Размер будущего V7 bundle
измеряется заново; stage1 preflight bytes не сертификат для нового artifact.
Lexical-only routing, не обрабатывающее все положенные model windows, не
называется model-mode. Если base не проходит, диагноз ведёт к измеримой
архитектурной оптимизации/дистилляции, не ослаблению лимита.

**Измеренный, но пока не объяснённый int8 risk002:** max all-position probability
delta `.324492455` small и `.536708832` base, хотя native→fp32 ONNX parity и
separate int8 reload прошли. Это не task accuracy/SpanF1 и ещё не active-answer
error: текущая сводка включала context и padding. Новая одноразовая corpus-free
comparison использует **сохранённые**002graphs, без повторного backward/export:
storedQInt8, QInt8+reduce_range, QUInt8; separately answer/context/pad и raw matrices.
Документированный U8S8 saturation — **одна гипотеза**, не установленная причина;
ISA flags/kernel path и обычная quantization/outlier sensitivity требуют анализа.
Отсутствие saturation у U8U8 не гарантирует маленький task delta. Новые
formats здесь не выбираются в production и не заменяют OOF quantized-quality
measurement. API source fetch дляORTv1.22.0 вернул404; это сохранено в
[research provenance](../../data/v7_additional_research_provenance.json),
точные reduce_range/QUInt8 calls теперь реально прошли authored tiny-MatMul
CI в47685760430,53PASS, не утверждением об успешно прочитанном source.

Однократная comparison **47686089126@1683d26SUCCESS**, оба slots,
[полный terminal report](../reports/v7-integrity-001.md), показала: на **active
answer** stock small maximum`.324492` → reduce_range`.078943`; base stock
`.505754` → unsigned`.392834` (reduced`.442166`). Это максимумы трёх фиксированных
fabricated shapes, **не** gold-quality evidence и не runtime selection. Base
runner сообщил VNNI; единственная saturation root cause не установлена, большой
base delta не исправлен. Новые repeats/candidate расширения этой регистрации
не выполняются. Task OOF quantized-quality/latency остаются обязательными.

### Если measured full-model CPU latency не проходит: genuine student, не lexical bypass

Дополнительные первичные источники:
[DistilBERT1910.01108v4, §§2–3](https://arxiv.org/html/1910.01108v4),
[TinyBERT1909.10351v5, §§2–3](https://arxiv.org/html/1909.10351v5).
DistilBERT сокращает depth вдвое, сочетает soft-target temperature loss, MLM и
cosine hidden-state alignment. В TinyBERT разделены general и task-specific
Transformer distillation: embeddings/attention/hidden/prediction-level losses.
Их English GLUE/устройственные speedups **не** наши SpanF1/CPU gates; «97% от
teacher» не гарантия сохранения rare hallucination recall или tokenFPR.

Переносимый contingency plan, **не текущая training authority**:

1. Сначала настоящий RuModernBERT-base teacher после synthetic→fit-local gold;
   teacher никогда не видит calibration/outer/test компоненты данного fit.
2. Только если собственный frozen runtime measurement выявляет bottleneck —
   заранее зарегистрированный shallow Transformer student token classifier,
   обучающий **свой encoder**, hard answer CE + teacher token-distribution KL.
   Это не encoder-features→GBM и не lexical-only routing. Не требуются hidden
   states генератора исходного ответа: teacher здесь — обученный нами detector.
3. Все model windows остаются покрыты; student teacher-logit cache разрешён
   только fit-local, source-bound и со всеми masks/coordinates. Состояние
   поддержанных/unsupported токенов teacher не становится безошибочной gold.
4. Каждая новая teacher/student fit/refit учитывается в nested DAG и compute;
   calibration/OOF/quantization/runtime bytes и speed измеряются **у поставляемого
   student**, не заимствуются у teacher. Teacher не кладётся в runtime bundle,
   если inference его не использует; если использует — его bytes/time входят.

Снижение depth/размерности не выбрано численно по этим статьям. Сначала нужны
base/small task evidence и полный end-to-end timer, а не extrapolation короткого
ORT forward. Внешние TinyBERT/DistilBERT code/model/data файлы не импортируются;
при будущем импорте нужен отдельный immutable license/provenance audit.
Такой путь — инженерная гипотеза для одновременного закрытия **всех** gates,
не основание объявить текущие targets недостижимыми или снизить их.

## 7. Что осталось исследовать/подтвердить перед numerical freeze

- [ ] Завершить запрошенную существенную исследовательскую фазу; elapsed
  «полдня» пока не подтверждены и никакой completion receipt не создан.
- [ ] Проверить transfer risk для gold annotation boundaries и long-context
  supervision на authored examples; затем запечатать единственный первый recipe.
- [x] CI fixtures generator/offsets/genuine token-gradient + adversarial tamper:
  **121/121, failures0/errors0/skips0** в47678840198@552f513, attempt1;
  [authenticated receipt](../../data/v7_preparation_fixtures_receipt.json).
  Только tiny authored fixtures, **не** corpus/model/task quality acceptance.
- [x] Corpus-free authored инженерные tests: **30/30, failures0/errors0/skips0**
  в47680273168@ce69315, attempt1; [receipt](../../data/v7_engineering_fixtures_receipt.json).
  Это tiny random encoder/ONNX, **не** реальный pretrained pilot.
- [x] Первый corpus-free CPU throughput/memory/export теперь есть в отдельном
  technical002 **47683498608@c4ab235SUCCESS**, [receipt](../../data/v7_engineering_002_pilot_receipt.json).
  Task throughput/quality/speed пока не измерены; int8 deltas требуют диагноза.
  [v7-pilot-001](../protocol/v7-engineering-pilot.md) **47680642922@ce69315FAILED**
  остаётся отрицательным, без terminal backward/export. Log diagnostic
  **47681645514@1459bfaFAILED** аутентифицировал только свой transport exception;
  первоначальная root cause неизвестна. Никаких дальнейших log retrieval или
  pilot001 reruns. [Оригинальный negative receipt](../../data/v7_engineering_pilot_receipt.json).
- [x] Authored full-coverage окна/offsets/fixed-evaluator counterexamples:
  **47683170224@c4ab235SUCCESS55PASS**; continuation lifecycle tests
  **47683167135@c4ab235SUCCESS33PASS**, везде0fail/error/skip.
- [x] Exact-gradient streaming + metadata/ORT API fixtures integrity001:
  **47685760430@1683d26SUCCESS53PASS/0fail/error/skip**,
  [receipt](../../data/v7_integrity_fixtures_receipt.json). Это authored механика,
  не throughput/memory/task outcome.
- [x] Partitioned existing-ONNX comparison, **sole47686089126@1683d26SUCCESS**,
  [authenticated receipt](../../data/v7_integrity_quantization_receipt.json).
  Base probability delta не устранён; нет task-quality, speed или runtime selection.
- [ ] Большая deterministic generation в manual CI; sample semantic review и
  source-bound admission receipt **до** первого synthetic pretrain.
- [x] TRAIN-only loader/label-blind5×3/streaming optimizer/checkpoint **authored code**:
  **47692347451@291680aSUCCESS180PASS/0fail/error/skip**,
  [receipt](../../data/v7_training_infrastructure_fixtures_receipt.json).
  Initial179-case FAIL сохранён; correction только в fault-injection test.
  Реальный gold551 payload не открывался; нет `load_registry()` с VAL.
- [ ] Отдельно разрешённый actual gold551 CI preflight, actual source partitions,
  fit-local membership/curriculum/compute ledger; это не выполнено180fixtures.
- [ ] Sealed numerical plan, raw artifacts, независимые refits и terminal receipts.

После OOF и speed gates: freeze одной конфигурации → **одна final VAL + point/CI
на итерацию V7**. При VAL≥.45 готовим held-протокол, но held открывается только
по отдельной последующей команде. При VAL<.45 — error/data/compute/decoder/loss
диагноз и следующая DL-гипотеза; не «ресурсы исчерпаны». V6 VAL остаётся закрытым
историческим результатом, не повторяется. Merge, runtime promotion и #25 release
этим документом не разрешены.

## 8. Follow-up: реальная ModernBERT архитектура и воспроизводимое long-fit continuation

### Что именно обещает ModernBERT paper — и чего не обещает

Повторно разобран version-pinned primary source
[Warner et al.,2412.13663v1,§§2.1–2.2,3.1.3,4](https://arxiv.org/html/2412.13663v1).
Это архитектурный/compute follow-up, не новый task-result и не импорт assets.

- В оригинале каждый третий layer global; остальные — local128, RoPE theta
  160000/10000 соответственно. Base —22layers/149M, large28/395M; модель
  оптимизирована под конкретный набор **GPU**, включая T4/A10/L4/4090.
  RuModernBERT надо брать по собственному уже pinned config/checkpoint, не
  переписывать его молча по описанию английской модели или после pilot.
- Предобучение —2T преимущественно английских tokens. Длинный native8192
  получен отдельным extension stage после1024-token pretraining. Архитектурное
  имя/окно само по себе не устанавливает русский span-transfer и не означает,
  что2M-input поместится без explicit complete window coverage.
- Unpadding использует variable-length FlashAttention/RoPE и jagged masks;
  packing не разрешает смешать независимые документы без attention isolation.
  В нашем CPU/eager/ONNX path **нет доказанной эквивалентной реализации** всех
  этих ускорений. Blindly переносить их GPU throughput в договорные timers нельзя.
- Efficiency setup§4 —8192synthetic documents на **одном RTX4090**, fixed512/
  8192 либо variable lengths около256/4096,10runs. Даже у авторов на fixed512
  исходные BERT/RoBERTa быстрее более крупного ModernBERT. Это не обещание
  cold CPU50k≤1s и не разрешение исключить tokenizer/init/decoder из timers.
- В long-context dense retrieval paper сам отмечает хуже OOD-transfer, чем у
  GTE-en-MLM, и необходимость domain tuning; хорошие ColBERT MaxSim результаты
  относятся к retrieval, **не** к minimal hallucination span matching.
- Paper использует StableAdamW с per-parameter update clipping и особый WSD
  pretraining schedule. Наш authored AdamW+gradient clipping — **не эта же
  оптимизация**, а контролируемый baseline-механизм. Нельзя из чужого pretraining
  LR вывести пригодность нашего task LR или назвать fixture измерением curriculum.

**Решение для следующего numerical plan:** preserve pinned native backbone;
полные counters всех source×answer windows/model tokens; явные fit-local
synthetic/gold/replay memberships; отдельно измерять реальные task memory,
throughput и export quality. Не менять global/local layers, attention kernel,
optimizer или LR после начала run. Дистилляция/другой kernel остаются отдельными
пререгистрированными гипотезами, не скрытым способом пройти speed gate.

### Почему checkpoint — это не только `model.state_dict()`

Version-pinned источники:
[PyTorch2.6 serialization, state dictionaries/weights_only](https://docs.pytorch.org/docs/2.6/notes/serialization.html),
[Optimizer.load_state_dict, parameter-name caveat](https://docs.pytorch.org/docs/2.6/generated/torch.optim.Optimizer.load_state_dict.html),
[PyTorch2.6 reproducibility, RNG/DataLoader](https://docs.pytorch.org/docs/2.6/notes/randomness.html).

1. Tensor views могут сохранять гораздо больший shared storage; независимый
   clone убирает эту связь, но требует реальной памяти. `state_dict()` ссылается
   на live tensors — оставлять такой Python object до будущего async save нельзя.
2. Default `weights_only=True` в2.6 ограничивает unpickling plain tensors и
   primitives, но **не аутентифицирует** источник файла. Нужны exact parent CI,
   manifest SHA, actual bytes, no-alias path и проверка до load. При unsupported
   global не делать `weights_only=False`/allowlisting «для удобства».
3. Optimizer загружает состояния по порядку parameter groups; `param_names`
   сами по себе не обеспечивают соответствие. Head/encoder reorder при одинаковых
   размерах — риск тихой подмены moments. Новый механизм закрепляет actual names/
   group order, формы, moments, step и конфигурацию.
4. Seed заново — не resume. Требуются moments, scheduler progress, **точный
   next effective-batch cursor**, torchCPU/Python/numpyMT19937 states. Отдельные
   NumPy Generator и DataLoader workers имеют собственные состояния; пока они
   не поддержаны, а не объявлены воспроизводимыми благодаря общему seed.
5. PyTorch не гарантирует bitwise reproducibility между releases/platforms/
   CPU иGPU. Авторский fresh-interpreter тест на том же runner может доказать
   только этот scope. CPU/ISA/build/threads/determinism mismatch должен остановить
   continuation, а не превратиться в незарегистрированный fresh restart.
6. Сбой между backward/optimizer/scheduler/commit-journal нельзя «исправить»
   сохранением старого cursor и уже изменённых весов. Object отбрасывается;
   восстанавливается только ранее committed state, незавершённый batch повторяется
   с его RNG. Старый attempted compute остаётся отдельным raw journal.

### Практический барьер перед большими данными

Новые механизмы описаны в
[инженерном protocol](../protocol/v7-training-infrastructure.md). Сейчас это
**source + authored CI test scope**, не свидетельство успешного gold551 read или
пройденной full-task continuation. Никакой numerical recipe ими не выбирается.

В будущей gold-adaptation фазе важна тонкость нормировки: одинаковый `gold_weight=4`
для всех членов gold-only weighted-mean batch **сокращается**. Реальная высокая
относительная масса gold требует явно смешанного replay/частоты presentation и
учёта actual weights на всём effective batch. Ни ускоренный subsampling gold,
ни незарегистрированный дополнительный epoch не могут маскировать эту ошибку.

Исследование остаётся **in progress**: этот follow-up не сертификат прошедших
«полдня», не `v7_research_completion.json`, не semantic dataset admission и не
право начать24k+2.4k/OOF/VAL. Новых third-party code/model/dataset files в продукт
не скопировано; использованы version-pinned документы и самостоятельно написанные
API-level механизмы.

### Authored continuation: результат и сохранённая первая ошибка

Проверка закончена в отдельно зарегистрированном scope:
[terminal training-infrastructure001 report](../reports/v7-training-infrastructure-001.md).
Первый source`2fe6f55`/run47691779734 дал178PASS+1FAIL: ошибочная instance-level
scheduler fault injection сама добавляла callable в `state_dict` и правильно
останавливалась schema guard до optimizer. Это подтверждено
[pinned PyTorch2.6 source](https://github.com/pytorch/pytorch/blob/1eba9b3aa3c43f86f4a2c807ac8e12c4a7767340/torch/optim/lr_scheduler.py);
actual LICENSE получен с тем же SHA, никакой upstream implementation не скопирован
в продукт. Неудавшийся URL отдельной generated-doc страницы не считается прочитанным.

Явная **test-only** amendment меняет только `tests/test_v7_fit_engine.py`:
class-method injection, прежнее строгое требование post-optimizer change,
дополнительная invalid-instance regression. Source`291680a`/
run47692347451: **180PASS/0fail/error/skip**, authenticated receipt сохранён.
Initial plan/FAIL не заменены; **trainer/loader/checkpoint implementation не
менялись**. Это same-runner authored mechanics, не actual gold read, не
pretrained/cross-job resume, не semantic admission или task acceptance.

## 9. SmoothQuant: мотивированная будущая int8-гипотеза, не диагноз наших графов

Разобран [Xiao et al.,2211.10438v3,§§2–4,5.1](https://arxiv.org/html/2211.10438v3).
Статья CC-BY4; code/model/data assets не скачивались и не заимствованы.
Никакой отдельной runtime/recipe authority этот literature follow-up не создаёт.

**Идея:** для linear `Y=XW` перенести часть per-input-channel масштаба из
activations в weights посредством `X·diag(s)^−1` и `diag(s)·W`.
В точной арифметике произведение одинаково; calibration выбирает `s` из
activation и weight maxima с параметром migration strengthα. Авторы используют
α=.5 дляOPT/BLOOM, .75дляGLM; это **не** обоснованный default для RuModernBERT.
Их activation statistics —512предложений Pile, а α выбирается на subset Pile
validation. Это иной dataset/границы исследования, не разрешение использовать
наш final VAL или импортировать Pile без прав/изоляции.

**Почему это не ещё один `reduce_range`:** smoothing меняет распределение до
квантования и weight tensors; saturated integer intermediate и coarse activation
range — разные потенциальные причины. Ни одна из них не доказана как sole cause
нашего base discrepancy. Сохранённые integrity001 comparisons и отрицательные
результаты не перезапускаются. Опубликованные OPT/BLOOM/GLM результаты и GPU
PyTorch/FasterTransformer speedups не являются нашим CPU/ONNX/token-quality evidence.

**Если task-trained OOF позже покажет quantization bottleneck**, следующая новая
пререгистрация должна содержать:

1. промежуточное matching fp32→equivalently reparameterized fp32 **до int8**,
   чтобы поймать ошибку shared QKV/LN/GeGLU/residual consumers; формальная identity
   одного MatMul не доказывает неизменность целого branch-sharing graph;
2. реальные activation range/outlier и layer/head/answer/context/padding
   diagnostics, а не вывод о root cause из одного максимума Δp;
3. calibration statistics только fit-local части соответствующего inner/base
   node, без C/outer targets/final VAL/held. Любой выборα/exclusions внутри
   зарегистрированного inner selection, с подсчитанными additional fits/exports;
4. actual integer operators, ONNX bytes **всех** нужных inference assets,
   offline reload, OOF quantized task delta/FP/FN и неизменённые cold/warm gates;
   simulated fake quant или хорошо совпавший fp32 intermediate недостаточны;
5. bounded scope: selective floating-point sensitive ops допустимы только при
   настоящем integer workload и выполненном суммарном≤530MB. Полный basefp32
   экспорт002 уже596624310bytes, поэтому «оставим всёfp32» само по себе не
   укладывается в standalone budget и тем более не сертифицирует ансамбль.

Это **резервная гипотеза после task data**, не новое измерение, не выбранный
runtime и не обещание ускорения. Доступный orthogonal путь — честная
fit-local distillation/shallow token student из§6; он также требует своего
registered compute/quality/speed evidence, а не lexical substitution.

Bibliography lead ZeroQuant не считается отдельно разобранным:
прямой запрос`2206.01861v2` в этом follow-up не удался, исходная работа не прочитана.
