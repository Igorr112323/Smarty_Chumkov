# Этап1 · единственный ограниченный современный encoder-трек

**Предварительная регистрация до model provisioning и task data.** Это новый
узкий трек после принятого отрицательного V6; не повтор SELECT/QC/silver/stack/
freeze/VAL и не разрешение других кампаний. Все операции с моделями/метриками —
manual CI текущей ветки, attempt1. Начало task stages — только после сборки
пакета отчёта части2 и corpus-free compatibility preflight.

## 1. Ровно два кандидата, без резервной скрытой сетки

| Slot | Upstream | Заранее выбранная ветка |
|---|---|---|
|small|`deepvk/RuModernBERT-small`|`patched-tokenizer`|
|base|`deepvk/RuModernBERT-base`|`patched-tokenizer`|

Оба — кандидаты на современный русский ModernBERT, не повтор старых tiny2/
DeepPavlov ruBERT-base. Год публикации, model-card license, фактический
`model_type`, immutable commit SHA, tokenizer/config/weights files и их bytes/
SHA проверяются **в CI до task inputs**; upstream benchmark не принимается за
наше измерение. Если дата/лицензия/архитектура не подтверждены, статус —
infeasible/unverified, а не подмена старым ruBERT. Третий кандидат не планируется.

`patched-tokenizer` — намеренно выбранная weights+tokenizer ревизия, не
безвредная локальная правка: upstream меняет embeddings для исправленных букв.
CI сначала разрешает её в immutable SHA, затем скачивает **только этот SHA**.
Main/patched не сравниваются по качеству. Не загружать remote Python code;
`trust_remote_code=False`, safetensors-only pretrained load, никаких random
fallback при отсутствующем `pytorch_model.bin`/несовместимых keys.

## 2. Candidate-CE и что именно остаётся одинаковым

Исследуется genuine joint `[CLS] document-context [SEP] candidate [SEP]`
verifier: pretrained ModernBERT + новая scalar CLS head; дообучается **только
последний encoder block и новая head**, остальные tensors frozen. Это не
whole-model fine-tuning и не frozen-pooled MLP. Input-only retrieval/windowing
берутся из прежнего `spanver.pair_verifier.Inputs`: document160tokens, claim96,
top1 context, все contiguous candidate windows, max pooling. Нельзя незаметно
отбросить длинные windows или ограничить только evaluation candidates.

Единственное вмешательство в frozen V6 pipeline — фиксированный CE risk blend
β=.10: `.90*saved_stack_gbm_risk + .10*CE_probability`. **Те же** candidate
coordinates/order, lexical и five-channel признаки, precision types/evidence,
pair gate и structured decoder. Новых lexical families, channel definitions,
data recipes, learned meta models или β-grid нет. Современный encoder работает
в CE-ветке; старые пять каналов frozen base не выдаются за признаки нового
encoder. Это явно двухветочная исследовательская конфигурация, не pure encoder
swap всего продукта. Matched control — сохранённый `stack_gbm` без CE.

Base features/scores/models не переобучаются. Его TRAIN scores не становятся
supervised признаками CE-training: CE получает только joint text input.
Нет in-sample stacking. Для каждого кандидата own inner policy выбирается
с теми же bounded type/gate selector и .40/.38 margin rules V6; calibration
labels не принадлежат outer fold. Матрицы/метрики/ограничения whole-chain
base OOF/DAG сохраняются. Выбор family по старому V6 OOF уже раскрыт;
новый track также не является fully selection-corrected independent study.

## 3. Фиксированная task-популяция и бюджет обучения

Evaluation: прежние corrected TRAIN551/213 gold reference и исходные3grouped
folds. CE-training: допустимый parent retained V6 winner с исходными
утверждёнными TRAIN labels плюс только его fit-local generated microclaims.
Это не новая QC коррекция и не повтор AI250 admission/annotation.
Source/donor/ancestor exclusions распространяются на **оба** target/calibration
folds перед каждым inner fit и на outer fold перед outer fit. Полная доступная
lineage проверяется прежними pure loaders/isolation helpers; unknown links
fail closed. VAL/held files и mixed VAL cache payloads не десериализуются.

На пару берётся до2кандидатов каждого IoU≥.5 класса с SHA-based selection.
Synthetic sample factor .35, per-pair normalization как в прежнем CE.
Encoded-identical inputs с conflicting labels quarantined; до1024 уникальных
окон на fit, до512 каждого класса, SHA order, без quality-adaptive добора.
Лимит задаётся **до результатов**; это отдельное ограничение малого track,
а не обещание оптимального обучения на всём TRAIN.

AdamW, seed0,2epochs, batch16, last-block LR2e−5, CLS LR1e−3,
weight_decay.01, clip_norm1, dropout off, positive weight=fit weighted neg/pos.
Нет checkpoint/early-stop/LR/epoch/seed search. Eager CPU,1thread,
`reference_compile=False`; padded attention mask сохраняется, token_type_ids
не передаются архитектуре, которая их не использует.

На каждый кандидат **6fresh CE fits +6independent-process refits**:
3outer +3inner. Independent process заново загружает исходный pretrained SHA,
начинает с seed0 и тех же encoded inputs; сравниваются learned tensor hashes,
frozen tensor hashes, фактическое изменение last block и int8 outputs/state.
Несовпадение — технический FAIL/infeasible, не best-of-two выбор. Нет full-TRAIN
retrain, новой VAL confirmation, held, semantic blind или product promotion.

## 4. Проверка настоящих int8 артефактов

Quantization — dynamic qint8 Linear (fbgemm), float embeddings/norms явно
сохраняются. Не называть это «все tensors int8» или RAM budget. Quantized state
пишется primitive/tensor-only format с `weights_only=True` offline reload;
нельзя разрешать arbitrary pickle globals/remote code ради загрузки.

Budget **530000000 bytes (decimal MB)** применяется к необходимым inference
weights двухветочной конфигурации: существующий tiny2 weight bundle + frozen
V6 inference models + новый полный CE int8 state. Отдельно публикуются bytes
нового state, config/tokenizer, всего deployable bundle и размер sum weights;
nominal parameter count не заменяет измерение. Каждая конечная fit export
перепроверяет actual budget, не только исходный pretrained preflight. Cached
training matrices/FP32 training snapshots не выдаются за inference assets.

Corpus-free preflight проверяет pretrained load без missing encoder tensors,
реальные attention/hidden outputs, CPU eager/quantized forward, offline strict
reload и equality повторной загрузки на authored input. Это не F1/quality/speed
qualification. Порог budget/compatibility не ослабляется. Несовместимый,
непомещающийся или недоступный артефакт — честный infeasible outcome; кандидат
не заменяется третьим после просмотра качества.

## 5. Отбор и завершение без расширения кампании

Primary: honest-policy outer micro SpanF1, tokenFPR и raw matrices; primary
20000 document/source-component bootstrap, whole-pair sensitivity, shared seeds
20261204/20261203. Paired contrasts к неизменному matched stack control;
Holm по двум заранее заданным кандидатам отдельно для F1 и FPR. Если кандидат
infeasible, это сохраняется, семейство сравнений не уменьшается ради значимости.
Conditional CI не включают refitting/annotation/model-selection uncertainty.

**Research inclusion:** ΔSpanF1≥+.005 absolute (**+.5 percentage points**) и
реализованный outer tokenFPR≤.40, successful independent refits/int8/offline/
actual-byte gates. Tie — меньший FPR, затем меньший фактический weight size,
затем slot small. Статистическая значимость не подставляется вместо этого
практического правила; широкие CI и multiplicity сообщаются. Если ни один
кандидат не проходит — отрицательный/неосуществимый результат в НТО, без
новой сетки/третьего кандидата/VAL rescue.

Даже inclusion даёт **research candidate**, не runtime acceptance или право
на финальный held. Speed gates §9.1 не меняются и не считаются пройденными
по upstream benchmark. Held — только по отдельной явной команде пользователя.
#25 ждёт permissions; никаких release операций этим протоколом не разрешено.
