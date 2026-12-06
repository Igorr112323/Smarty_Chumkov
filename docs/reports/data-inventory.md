# V6 — инвентаризация данных, provenance и изоляция

## 1. Область отчёта и проверяемые receipts

Этот исторический receipt описывает параллельное дополнение **A–F**, а не завершение исходной
кампании V6 1→2→3→4→5→6. Финальный campaign retrain, изменение gold, promotion
и blind control **не разрешены самим этим отчётом**. Новое разрешение пользователя
на Parts1–5 и combined VAL-only retrain, не ожидающий A/B, зарегистрировано
отдельно в [parallel-front plan](../v6-parallel-levers-plan.md) и
[Phase-S protocol](../v6-parallel-study-plan.md); исторические ограничения
supplement ниже не отменяют этот новый research scope. Старые measured pins
и завершённый MT/probe остаются закрыты. Held по-прежнему не открывается.
Реальных независимых проходов
A/B, исторического guide/cohort lock и арбитража пока нет; human agreement —
**null / не измерено**, не 0 и не model–human F1.

**Короткий итог исторического дополнения A–F:**
- Все29 source paths инвентаризированы; в пяти QC-passed research outputs
  **0 запрещённых VAL/held overlaps**. Не все исходные корпуса прошли QC.
- Один fixed silver.20 arm: VAL SpanF1 **.436975→.423729**, **−1.3246 pp**;
  candidate rejected, runtime не изменён.
- Original-human mFAVA diagnostic: **F1=.285714**, n=2 outside-gold inputs,
  **оба имеют prior TRAIN exposure**; independent examples0, A/B agreementnull.
- 102-ID contamination подтверждена; current-held3 остаётся неразрешённой
  version-specific регрессией. MT bundle полный, human translation QC нет.

| Шаг | Исходная CI identity | Что действительно подтверждено |
|---|---|---|
| Census | [47501895534](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47501895534), attempt1, `7a04b173b751436d10834ba471d0e437537a1d1c`, SUCCESS | Схемы, доступность, document/ID overlaps; не обучение и не annotation QC |
| Восстановление census | [47502124909](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47502124909), `09bd70b90750004534ab48d289d09ecb6d118153`, SUCCESS | Только транспорт двух прежних отчётов через GitHub API; census не повторялся |
| Coordinates/isolation/MT audit | [47502932121](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47502932121), attempt1, `2ff5ed46cbf53374118c49f65cedc9786efcad14`, SUCCESS | Проверка source SHA, карантин до импорта аннотаций, QC изолированных outputs, identity mFAVA, завершённого MT bundle |
| Frozen human diagnostic + silver | [47504236560](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47504236560), attempt1, `9ae42b35c4830615fa1b17c2c2f0d972a3e01846`, SUCCESS | 985 mechanical tests без skips; frozen diagnostic; оба fresh fit и отдельные exact refits PASS, **silver quality хуже**, без promotion |

[Durable evidence index](v6-auxiliary-evidence/index.json) содержит точные SHA и
исходные run identity сохранённых публичных JSON. Основные отчёты:
[census](v6-auxiliary-evidence/census.json),
[QC](v6-auxiliary-evidence/auxiliary-qc.json),
[все 267 mFAVA mappings](v6-auxiliary-evidence/auxiliary-mapping.json),
[registry receipt](v6-auxiliary-evidence/auxiliary-registry-receipt.json),
[translation audit](v6-auxiliary-evidence/translation-audit-v6.json),
[raw silver/VAL/FP-FN results](v6-auxiliary-evidence/auxiliary-experiment.json),
[raw human probe](v6-auxiliary-evidence/mfava-human-probe.json),
[coordinate/RuFacts signatures](v6-auxiliary-evidence/auxiliary-coordinate-signatures.json).
Source-text JSONL и protected-held artifact для разработки не скачивались.
Полный opaque-ID quarantine ledger остаётся в artifact `v6-auxiliary-qc`
**15925431496** и в CI-bot evidence на issue28; его SHA закреплён в receipt.

Все корпусные QC/метрики/fit — **в CI**. Локально выполнялись только тесты на
искусственных fixtures и чтение кода, документации и уже опубликованных
агрегатных receipts. Ни `gold.jsonl`, ни `gold1200*.jsonl`, ни held не открывались
заново, в том числе для SHA. При exclusion auxiliary documents неизбежно
хешировались и те тексты, которые совпадают с protected fingerprints: это
**не** утверждение «ни один дубликат held-текста не был прочитан».

## Новый coordinate-first parallel front (отдельный scope, не повтор supplement)

[CI47511311367](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47511311367)
@`8d33ca1`, attempt1, SUCCESS, **без fit/inference**: полный raw gold TRAIN+VAL
имеет **208 I /14 E-only /67 neither** spans; safe raw mFAVA4 I/1 neither.
Uniform exact supplied-text E→I исправление14 endpoints изменило **7 TRAIN
+5 VAL пар**, ещё2 source изменения поглотил union. Это отдельный sidecar,
не перезапись approved parent и не завершённая semantic relabeling.
**CURRENT** v26 до C1U: **395/395 I**, `start+len−1` создаёт endpoint один раз;
**ARCHIVED** v26:512/512 E, не читается текущим generator. Двойного `−1` в
current lineage не обнаружено. **67+1 unresolved strings не исправлялись
догадкой**. Post-C1U equality не independent annotation confirmation.

Подготовлены6000 explicit synthetic pairs/6500 spans и1000 RuFacts weak pairs.
Затем отдельный sole **[Phase-S CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018)**
@`6291d02`, attempt1, **SUCCESS /quality goal FAIL** завершил13 full arms,
включая четыре isolated lexical families, all-four, TRAIN OOF и RuFacts.1/.2/.3.
Каждый lexical/gate/head triplet независимо точно refit в отдельном процессе;
3 OOF forests также. **1036 mechanical PASS**, не human review.

| Новый parallel lever, свободный VAL operating point | SpanF1 | Δ против corrected control |
|---|---:|---:|
| original fresh reference /corrected control | **.4369747899** | .0000000000 |
| +6000 synthetic | .3652173913 | **−.0717573986** |
| +TRAIN OOF mining | .3826086957 | **−.0543660943** |
| лучшая отдельная lexical family: phrase coverage | .4098360656 | **−.0271387243** |
| all-four lexical | .3773584906 | **−.0596162993** |
| лучший RuFacts weight.1 | .3937007874 | **−.0432740025** |
| combined frozen, rejected for promotion | **.3826086957** | **−.0543660943** |

Label-only rescoring старых predictions на corrected VAL **не изменило ни одну
raw metric**; coordinate refit после свободной selection также не улучшил
SpanF1. Ни один lexical family/all-four не прошёл≥+.005, accepted set пуст;
RuFacts не включён по prospective rule. Combined заморожен по плану, после
чего genuine five-channel full-VAL150 runtime parity **PASS**, без tuning.
Цель≥.46 **не достигнута**; текущий control остаётся fallback, product defaults
не изменены. Held/A/B/control/speed acceptance этим не закрыты.

Полная таблица `dataset→convention→−1→off-by-one`, correction log, SHA,
13-arm numerical/FN–FP/raw-four-matrix map и дальнейший human-gold путь к.50 —
в [parallel-front report](v6-parallel-front.md). Отдельный
[terminal receipt](../../data/levers_v6_study_receipt.json) запрещает повтор;
artifact15930378851 содержит raw matrices/repeats/search curves/freeze, а
[public evidence index](v6-parallel-evidence/index.json) — неизменённые reports.
Старые таблицы/метрики ниже по-прежнему относятся к завершённому supplement,
не подменены новыми результатами и не объявлены human-review acceptance.

## 2. Источники и права: все коллекции `Dataset/`

Имена файлов с `val` ниже относятся к **upstream** split, не к нашему VAL.
Любое разрешённое использование таких auxiliary данных — TRAIN-only после
проверки нашей изоляции. Отсутствие hallucination spans не превращает
unlabeled/QA/retrieval record в проверенный clean.

### Первичные источники и границы provenance

- **RusHallu-RAG:** [primary README@345907f](https://github.com/feudor2/RusHallu-RAG/blob/345907f983da91e1b7720b5944d982ea9c9aeb83/README.md)
  явно различает human gold `results/annotation/human/merged/`, LLM annotations
  и RAG generation. Есть Apache-2.0 badge, но нет root LICENSE / распознанной
  GitHub license. Badge не является проверенным разрешением на все underlying
  тексты SberQuAD/eLibrary. Имена отдельных human annotators и их исходный
  guide в локальных CSV не записаны; наш семиклассовый `classify` — не human
  annotation нового типа.
- **mFAVA:** [primary@41a57fd](https://github.com/WorldHellow/mHallucinations-LLM/tree/41a57fdfce79e05bfa8a943ff4e92517c6b9309d),
  paper *How Much Do LLMs Hallucinate across Languages?*, Islam, Lauscher,
  Glavaš, arXiv2502.12769. README отдельно описывает MT training, GPT-4 silver и
  human gold пяти языков. Локальная combined gold копия побайтно привязана
  к upstream Git blob в CI; это существенно сильнее совпадения имени каталога.
  CC-BY4 указан во [вторичном Masader catalog](https://github.com/ARBML/masader/blob/7fc471dd93b46df1ee2b18d3d9e046155061e743/datasets/mfava.json),
  но primary GitHub LICENSE отсутствует; primary HF card/полный annotator
  protocol здесь не проверены. Не заявляются unrestricted redistribution или
  новые окончательно разрешённые human TRAIN данные.
- **RuFacts:** локальный [README](../../Dataset/RuFacts/README.md) ссылается на
  Kaggle `internal-fact-checking-for-the-russian-language`, явно закрепляет
  права организаторов и `[start,end)`. Первичная competition-rights страница
  и индивидуальные annotator identities не проверены; размещение файла «для
  воспроизводимости» не создаёт свободную лицензию.
- **ruSciFact:** найден [вероятный primary project@a2e8000](https://github.com/mlsa-iai-msu-lab/ruscifact/tree/a2e80002cf50157fea4bc93157835fea1312db52).
  README описывает LLM-generated scientific facts с последующим expert markup,
  а также отдельный SciFact MT pipeline. Root LICENSE нет. **Точное происхождение
  именно локальных parquet не установлено:** совпадающие `ru_abstract`/
  `ruscifact` поля не доказывают ни byte identity, ни human-only происхождение.
- **SberQuAD / ruSciBench:** локальные parquet происходят из QA/retrieval
  экосистемы, используемой RusHallu. Immutable source revision и лицензия
  конкретного экспорта не предоставлены; для двух LFS targets нет содержимого.
  Нельзя выводить права/число строк из имени или pointer size.
- **RAGTruth:** [primary@c103204](https://github.com/ParticleMedia/RAGTruth/tree/c103204b9ce28d6bbad859304bf30de72b8ed8fe),
  реальный [MIT LICENSE](https://github.com/ParticleMedia/RAGTruth/blob/c103204b9ce28d6bbad859304bf30de72b8ed8fe/LICENSE),
  blob `71ba6fcf69d6c0d3c246115c237d63ab98a5baad`. Human EN hallucination labels;
  локальный README указывает 2–3 annotators/example, но индивидуальный
  per-record reviewer ledger не поставлен. MIT не отменяет прав на underlying
  news/QA texts и условий translation endpoint. **MT RU не human-verified RU.**

### Файлы, метод аннотирования, координаты и прежнее использование

`I` = Unicode code-point offsets, первый **и последний** символ включены.
`E` = `[start,end)`, преобразуется в I только явным `end-1`.

| Файл в `Dataset/` | Доступный объём | Кто/как создал метки, стиль и source coordinates | Предыдущее использование; допуск сейчас |
|---|---:|---|---|
| `1_rushallu_rag_gold/ruscibench-rag.csv` | 345 пар | Human substrings в `answer`, без offsets; научные RAG ответы. Имена annotators отсутствуют. Нынешний strict auxiliary adapter требует единственного exact occurrence; исторический `spanver.locate` допускал также normalized matching и выбор ещё не использованного occurrence | Источник исторического gold, TRAIN/VAL/test. Только audit; не новый независимый набор |
| `1_rushallu_rag_gold/sberquad-rag.csv` | 655 пар | То же, общий/энциклопедический домен; substring→I, не source-exclusive offsets | То же; protected overlaps исключены до разбора labels |
| `2_rushallu_rag_pairs/ruscibench-train-rag.parquet` | **LFS pointer**, строки неизвестны | Retrieval/generated pair pool, не human boundary gold; координат нет | Содержимое не получено, QC/admission отсутствуют |
| `2_rushallu_rag_pairs/sberquad-train-rag.parquet` | 1626 пар | RAG generation/retrieval pool; target hallucination spans отсутствуют | Исторические unlabeled/candidate эксперименты и blacklist; не clean/boundary supervision |
| `3_rufacts/rufacts_train.json` | 4677 пар | Competition pair labels `evidence/claim/label`; исходный reviewer method/identity неизвестны; target offsets отсутствуют | Источник v19 clean/donor pool; weak classification TRAIN only, права организаторов; не admitted в silver arm |
| `3_rufacts/rufacts_val.json` | 1559 пар | То же; upstream `val` не наш evaluation split | То же |
| `5_ruscifact/ruscifact_train.parquet` | 564 пары | Claim/abstract relation labels, не hallucination boundary gold. Локальная generation/expert/MT lineage не удостоверена; target offsets нет | v19 donor/clean pool; audit-only, права не разрешены |
| `5_ruscifact/ruscifact_val.parquet` | 564 пары | То же | То же |
| `6_sberquad/sberquad_train.parquet` | 45 328 QA строк | Extractive QA `answers.answer_start + text` в **document**, а не ошибочные фрагменты ответа. Human annotation provenance конкретного экспорта неизвестна | v16/v19 contexts, flips и donors; не hallucination gold |
| `7_ruscibench/ru_sci_bench_ru.parquet` | **LFS pointer**, строки неизвестны | Retrieval/scientific abstracts, target hallucination offsets нет | Нет доступного содержимого, QC или admission |
| `RuFacts/train_with_spans.json` | 4677 пар | `evidence_facts`/`claim_facts`: короткие fact units, **E**, независимый `span` text. Имена annotators/процедура не поставлены | Legacy `convert_rufacts.py` пытался сделать localized labels и имел clamp; в V6 это запрещено. Только weak candidate/classification TRAIN |
| `RuFacts/val_with_spans.json` | 1559 пар | То же | То же; upstream split не допускается в наш VAL |
| `mFAVA_ru/test.json` | 1411 multilingual; **267 Russian** | Оригинальное поле **human `gold_annotations`**, шесть XML-tag типов; positional tag boundaries→I. `silver_annotations` не используется | v1/v2/v3, folds, исторические эксперименты и v19 donor pool; только frozen exposure-qualified diagnostic / future human queue, не independent evaluation |
| `RAGTruth_en/response.jsonl` | 17 790 ответов; historical/source total 14 289 labels | Human EN, четыре source типа, **E**, независимый `text`; EN domain, не RU human labels | Источник двух разных MT производных и прошлых training studies. Возможная отдельная initialization/pretraining после admission; в новом silver arm EN не добавлен |
| `RAGTruth_en/source_info.jsonl` | 2965 sources | Source documents/metadata, **нет target spans**; join по `source_id` | Тексты для перевода, adapter source join, не самостоятельная hallucination annotation |
| `RAGTruth_ru/ragtruth_ru.jsonl` | 6000 positives / 7830 spans | Google piecewise MT, склейка фрагментов с переносом EN labels; **I**. Это machine-transferred weak supervision, без human RU review | Legacy v9 augmentation/pointer scripts и v19 exposure. В новом arm только 600 фиксированных QC/isolation-passed pairs |
| `RAGTruth_ru/ragtruth_ru_negative.jsonl` | 1500 negatives | MT EN negative responses; **нет target spans**, не новая human clean проверка | v19 clean/donor pool. В новом arm только 150 уникальных document-isolated pairs |

Companion `README.md` в `RuFacts/`, `RAGTruth_en/`, `RAGTruth_ru/` — документы
provenance, не дополнительные датасеты. Других коллекций/файлов данных в
`Dataset/` при census не было. Права в пределах каждой строки наследуются
соответствующему источнику выше; generated/MT/converted status не даёт новой
свободной лицензии.

## 3. Производные: gold и исторические training inputs

Объёмы protected gold взяты **только из уже опубликованных**
`artifacts/report.json`, `gold1200_report.json`, `gold1200_v2_report.json`,
`gold1200_v3_manifest.json` и approved freeze; это не новый просмотр held.

| Производная в `artifacts/` | Объём / annotation lineage / границы | Права, прежнее использование и статус |
|---|---|---|
| `gold.jsonl` | 1000 RusHallu пар / 423 spans по публичному report. `spanver/build.py`: human strings→exact/normalized locate→I; `classify` программно преобразует шесть source classes в локальные семь | Наследует RusHallu/underlying rights. Исторические train/val/test; protected, не opened/QC заново. Не вся преобразованная type-разметка human |
| `gold1200.jsonl` (v1) | 1000 RusHallu +200 mFAVA; 501 historical held pairs всего. mFAVA conversion принимал только часть тегов, ≥3 chars, NBSP replacement, first `find`; ещё 48 шли отдельно в train | Не human re-review. Historical audit only, не admission; SHA `7a27f08b…ff9b1c` из прежнего manifest |
| `gold1200_v2.jsonl` | 1200 пар; selected mFAVA 150 TRAIN/50 held, held total351. Конвертированы 248 Russian positives /674 spans во всей converted pool, не все267. Код всё ещё `answer.find(text)`, несмотря на название «positional tag walk» в старом отчёте | Нельзя ретроактивно считать positional/human correction. Historical held-v1/train contamination воспроизводится ниже. Protected metadata-only; SHA `28e21f0e…400af4e` |
| `gold1200_v3.jsonl` | 1200 пар; C1 minimal-containing-clause + whitespace trimming/dedup, **declared I, фактические protected slices здесь не проверялись**; archived held351/271 spans по manifest. Это изменённые относительно original human boundaries | Protected metadata-only; C1 не отдельная human annotation. SHA `91039851…951a9e5`; current frozen held labels имеют другие structural counts после C1U/P1, не quality comparison |
| `gold_v3.jsonl` | 699 RusHallu TRAIN+VAL /289 spans по старому manifest; C1, **raw mixed/stale, не uniformly I**: среди safe TRAIN235 spans172 exact I/9 exact E/54 neither; новый полный TRAIN+VAL audit208 I/14 E/67 neither. В прошлом audit 150 VAL rows skipped; 493/549 остальных прошли strict raw QC, 56 имеют stale span text | Исходный компонент approved parent, где уже применены C1U/P1. Новый auxiliary audit **не переписывает** ни его, ни parent; не independent data |
| `mfava_train_extra.jsonl` | 48 v1 converted TRAIN pairs; **declared I** (5/5 safe spans exact I, protected rows не проверялись), частичный набор типов/short-span drop. Из них только 2 не пересекаются с historical-held documents | Наследует нерешённые mFAVA права; старое обучение, donor/fold exposure; не добавляется заново |
| `mfava_train_v2.jsonl` | 150 TRAIN /398 spans по historical report. **Declared I**, 5/5 safe spans exact I; protected148 rows не проверялись. `find`/normalization/type collapse | 148 document overlaps с held union, в т.ч. **102 pair-ID**; historical contaminated training input, новый loader не принимает |
| `mfava_train_v3.jsonl` | 148 /391 spans после C1; **declared I**, safe5 spans4 exact I/1 neither; protected spans не проверялись. Исключались `mfava000947`/`mfava000949` по document overlap | 146 document overlaps/102 historical-held IDs. Только две безопасные parent строки остаются после старого freeze; одна имеет stale raw text, уже mechanically repaired в parent. Нельзя называть все148 held-only или неиспользованными |
| `rushallu_style_v26.jsonl` | 512 programmatic synthetic pairs: whole/clause/short вставка TRAIN donor clause; фактически **E**, исторически ошибочно declared I, не human gold | Все512 не проходят QC по прежней inclusive декларации (423 bounds +89 mismatches). Дополнительный CI подтвердил exclusive exact slice у512/512, metadata исправлена, но bytes/карантин/admission не изменены. Approved parent использует отдельную TRAIN-only regenerated версию, не эти bytes; это не новая V6 5–10k augmentation |
| `ru_clause_gen_v19.jsonl` | 1659 programmatic pairs /1354 inserted spans: one/two-clause, short/whole, clean negatives; **1332/1332 safe supplied spans exact I**, protected22 spans не проверялись. v19 generator seed42, no manual annotation | Donors/clean bases из mFAVA, MT RAGTruth, RuFacts, RuSciFact, SberQuAD; наследует все ограничения. 21 held-union document quarantined; 1638 остаются в неизменённом parent. Donor lineage не полностью восстанавливается |
| `ragtruth_ru/data_ru.jsonl` | 7664 положительных whole-field Actions translations, 14 289 transferred spans; I, fuzzy/exact/unverified alignment | NLLB MT weak TRAIN only, **не human RU**. Использовался в legacy v27/v27b/v28 pipeline; новый эксперимент его не подменяет вместо Dataset Google-MT |
| `ragtruth_ru/original_en.jsonl` | 7664 EN positive originals, 14 289 labels с ключом **`end_exclusive`**, E | Оригинальные human **EN** labels / источник переводов, не human RU. Generic `machine-transferred silver` в старом QC metadata для EN — неточность, исправленная в текущем source manifest; оригинальный CI receipt не переписывается |

Полные SHA, исходные conventions, размеры, причины отказа — в
[текущем source manifest](../../data/auxiliary_sources_v6.json) и исходном CI QC
JSON. Metadata errata после измерения явно перечислены в manifest:
подтверждённый v26 E, EN-original/source-document origin и найденный candidate
primary ruSciFact. **Source bytes, прежние QC/output receipts, membership и
plan@9ae42b3 не менялись**; исправление декларации само по себе не новое
admission. Причины отказа старого QC относятся к его прежнему snapshot.
Source bytes не исправлялись по результатам оценки модели. Исторические README/pin
утверждения вроде «mFAVA148 не обучались», «v2 positional» или «перевод
verified значит human verified» не принимаются как доказательства.

**Неизменённый approved parent:** `data-v4.1.0`, manifest SHA
`902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb`;
TRAIN **2584/1940 spans**, VAL **150/49 spans**. TRAIN SHA
`9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a`,
VAL SHA `d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6`.
C1U/P1 — общие механические reconciliation rules, не новая semantic verification.
`span.text` после C1U переписан по offsets: его equality не подтверждает
независимо исходную разметку или отсутствие off-by-one. Текущий generator v26
конструирует `start+len(clause)-1`, а не читает end из архивных512 E.
Последующий coordinate-first CI47511311367 проверил всю доступную current
цепочку до/после C1U:395/395 supplied donor clauses inclusive на обеих стадиях;
двойной decrement не найден. Это не сертификат сохранности отсутствующих
pre-C1 human annotation fields.
Held частично содержит **original-human mFAVA-derived** аннотацию; это факт
provenance и ценности контроля, не новая оценка качества и не сертификат
сохранности исходных human boundaries после C1/C1U.
Held351/248 — **старые structural counts**, не открытие/оценка качества held.
Старые contaminated weights не «разобучаются» фильтрацией данных.

## 4. Document-level overlaps и исторические регрессии

Проверены raw SHA, **NFC + casefold + collapse whitespace** hash, component
text / supplied document IDs и pair IDs; где есть donor hash — и он. Это
точное normalized equality, **не** произвольный semantic/paraphrase detector.
Fingerprint файл SHA `ba030d7d…e02e75d` закреплён approved freeze. Historical-held
union содержит 2418 document keys /501 pair IDs; VAL — 742 keys /150 IDs.
**Число keys не равно числу документов.**

Ниже — количество auxiliary **строк**, у которых найден document **или** ID hit.
Отдельные distinct-document и match-kind counts доступны в QC JSON. Это не
размер admitted training и не held quality.

| Источник | H: historical-held union | V: наш VAL | T: approved TRAIN |
|---|---:|---:|---:|
| RusHallu ruscibench CSV | 94 | 30 | 221 |
| RusHallu sberquad CSV | 207 | 120 | 328 |
| Sberquad train-rag parquet | 64 | 69 | 72 |
| RuFacts pair train / val | 0 / 0 | 0 / 0 | 386 /125 |
| RuFacts with_spans train / val | 0 / 0 | 0 / 0 | 386 /125 |
| RuSciFact train / val | **1 /0** | **1 /0** | **316 /335** |
| SberQuAD QA | 5 (1 doc) | 4 (1 doc) | 0 |
| mFAVA Russian267 | 248 (181 docs,200 IDs) | 0 | 9 (6 docs,2 IDs) |
| RAGTruth EN responses / source_info | 0 /0 | 0 /0 | 0 /0 |
| Dataset RAGTruth RU positive / negative | 0 /0 | 0 /0 | 554 /474 |
| gold_v3 | 0 | 150 | 549 |
| mfava_train_extra | 46 (45 docs) | 0 | 2 |
| mfava_train_v2 | 148 (87 docs;102 IDs) | 0 | 2 |
| mfava_train_v3 | 146 (85 docs;102 IDs) | 0 | 2 |
| rushallu_style_v26 | 0 | 0 | 512 |
| ru_clause_gen_v19 | **21 docs** | 0 | 1638 |
| Actions RU / archived EN | 0 /0 | 0 /0 | 0 /0 |

Для двух LFS sources overlap **неизвестен**, не 0. Для protected gold* —
metadata-only, не fresh scan. В оригинальном census RuSciFact564+564 были
unmapped; указанные **1H/1V/316T и 0H/0V/335T** получены позднее в QC после
явного mapping `ru_abstract`/`ruscifact`, не приписываются старому run.
Отсутствие exact overlap у MT не доказывает отсутствие переведённых/донорских
парафраз или предшествующего экспериментального exposure.

### Обязательные known-bad случаи

1. **102 held-v1 pair IDs в старом mFAVA TRAIN:** CI воспроизвёл 102 у v2,
   `held_v1_102_regression_passed=true`; v3 также имеет102 ID collisions. Все
   соответствующие auxiliary строки исключены, без чтения protected файлов.
2. **Заявленные 3 текущих held документа v19:** точное значение **не
   подтверждено**. Доступные публичные fingerprints объединяют исторические
   версии; воспроизведён **21 distinct document** в historical-held union.
   Текущий held — подмножество этой union, поэтому исключены все21, более
   консервативно. **21 нельзя выдавать за проверку именно3.** Для точной
   регрессии нужны уже разрешённые version-specific opaque fingerprints,
   а не новое открытие held.

QC quarantine ledger имеет **11 705 записей причин** по разным source
collections, не 11 705 уникальных плохих примеров: 374 VAL hits, 980 historical
held hits, adapter/QC failures, duplicate inputs/documents и заранее заданные
source caps. В частности, 1588 exclusions — повтор выбранного silver document,
5160 — фиксированный cap, не ошибочная разметка. Модель на protected overlaps
не запускалась, annotation adapter для них не вызывался.

## 5. Координаты, QC и стиль границ

Единая строгая реализация — [`tools/span_coordinates.py`](../../tools/span_coordinates.py).
`[start,end)` → I означает `end_inclusive=end-1`, а не `start+len`;
для start+text конец равен `start+len(text)-1`. Проверяется точный Unicode
slice без trim/normalization/clip/`find` relocation. Тесты покрывают один
символ, символ в конце текста, пустые/инвертированные/вышедшие за текст ranges,
неinteger offsets, supplied-text mismatch и ошибку off-by-one.

Каждый доступный source проверен по явному coordinate manifest. Source SHA
должен совпасть с census до чтения labels; fingerprint exclusion выполняется
**до annotation adapter**. Проверяются bounds, supplied source text где он есть,
распределения lengths, duplicate IDs/normalized inputs/spans. Ошибка не
превращается в clean label. Повтор документа с разными ответами учитывается,
но это не то же самое, что одинаковый input; новый silver cohort дополнительно
ограничен одним выбранным примером на normalized document.

Ниже длины **только unprotected QC-passed** фрагментов, не estimates на hidden
полном источнике. I-length = `end-start+1`.

| Популяция | Passed pairs | Passed spans / units | Длина min / median / max, chars |
|---|---:|---:|---|
| RusHallu ruscibench unprotected | 221 | 155 | 13 /235 /1363 |
| RusHallu sberquad unprotected | 328 | 90 | 5 /102 /535 |
| RuFacts fact train | 3942 | 539 **weak units** | 1 /2 /15 |
| RuFacts fact val | 1320 | 167 **weak units** | 1 /2 /13 |
| mFAVA recoverable unprotected human | 4 | 12 | 1 /54 /145 |
| RAGTruth EN, joined sources | 17 668 | 14 091 | 1 /32 /1441 |
| Dataset RAGTruth RU positives | 6000 | 7830 | 1 /41 /1575 |
| gold_v3 raw unprotected | 493 | 161 | 22 /201 /1217 |
| mfava_train_extra raw unprotected | 2 | 5 | 26 /87 /128 |
| mfava_train_v2 raw unprotected | 2 | 5 | 26 /87 /128 |
| mfava_train_v3 raw unprotected | 1 | 4 | 82 /97.5 /128 |
| v19 unprotected | 1638 | 1332 | 20 /155 /435 |
| Actions RU strict whole-pair pass | 5807 | 9284 | 1 /38 /951 |
| archived EN strict pass | 7610 | 14 091 | 1 /32 /1441 |

Для unlabeled/retrieval/pair-only/negative sources target span length — **N/A**,
не «нулевая human длина». Для LFS и protected gold fresh lengths неизвестны;
старый публичный `gold.jsonl` report даёт 423 spans, median145/min5/max1363,
но не считается новым QC. У SberQuAD выявлено10 235 QA coordinate/text errors
среди непротектированных QA units — это не hallucination labels и не основание
использовать оставшиеся QA как boundary gold.

**Важное ограничение:** у всех7830 span records старого Dataset Google-MT RU
отсутствует независимо предоставленный `span.text`. Adapter создаёт точный
slice, но это проверяет bounds/выходной формат, **не независимое совпадение с
человеческой или MT annotation string**. Поле
`original_independent_span_text_missing=7830` сохранено. У нового выбранного
silver slice equality поэтому также не является human semantic QC.

Сильные whole-pair отказы: у Actions RU 1808 записей содержат unverified
transferred spans (весь пример исключён), ещё49 не проходят converted QC;
у EN54 converted failures и68 duplicate inputs. **В завершённом supplement**
у gold_v3/старого v26 stale coordinates не исправлялись ради нового результата;
основной parent уже имеет собственную прежнюю механическую C1U/P1 версию.
Последующий Phase P отдельно исправил только14 доказанных exact E-only source
endpoints до rebuild в новом sidecar, не переписав эти historical receipts. Дополнительный source-text
signature audit измеряет, где **исходный** supplied text действительно
совпадает с exclusive, но не inclusive slice; арифметики `end=start+len`
самой по себе недостаточно для ремонта. CI47504236560 подтвердил **512/512**
таких спанов у archived v26 и **9** у raw unprotected gold_v3; ещё54 gold_v3
спана не совпадают ни с одним из этих двух slices. У unprotected v19 **1332/1332**
совпадают с inclusive, exclusive-only0. Это конкретная regression против
`end=start+len`, а не эвристика по длине. Source coordinate metadata v26
исправлена на E с привязкой к этому receipt; сами512 pairs не ремонтировались,
не переоценивались на VAL и не admitted. Автоматического угадывания convention
или label repair нет.

## 6. mFAVA: human reference, mapping и exposure

CI подтвердил точное совпадение local combined file Git blob
**`5ceadcb8d156b89782f9386614cdaa1c5de5dedd`** с immutable primary source
`datasets/hallucination_detection/gold-languages/combined_gold_languages.json`.
Russian-only primary blob — `98e1984df9955e1fda4c788b94eb010dd410fba4`.
Human origin поля и **267 Russian pairs** подтверждены; заявленные **793 spans
во всех267** не пересчитаны: labels248 protected-overlap rows намеренно не
парсились. Нельзя подменять этот claim историческими673/674 spans
частичного old converter.

[Mapping267](v6-auxiliary-evidence/auxiliary-mapping.json) сохраняет source order
ID, normalized document hash, overlaps и версии:

- v1 extra200 membership — 200; old train_extra —48;
- v2 train membership —150; v3 train membership —148;
- outside union of all gold1200 pair memberships —19, **не independent19**;
- current extra50 mapping: **169 definitely-not /98 unknown /0 individually
  confirmed-present**. Это не утверждение «held extra пуст»: из union-only
  metadata нельзя выделить текущие50. `null` сохранён, held не открывается.

После консервативного document exclusion остаются19 строк: **14** имеют
несовпадение untagged annotation с raw `generated_text`, **1** — unclosed tag.
Они quarantined без текстового «исправления». Только **4 pairs /12 human spans**
проходят строгий positional parser, сохраняющий все шесть типов, повторы,
whitespace и one-character spans. Это размер импортируемого безопасного
остатка, **не** утверждение, что human annotations существуют только у4/267.

| Cohort, закреплённый до inference в probe-lock | Pairs / original spans | Exposure / допустимый вывод |
|---|---:|---|
| `mfava_probe.jsonl` outside all gold1200 | 2 /6 | `mfava000948` имеет подтверждённый v19 donor-fragment exposure (`ruclv19_001530`); `mfava000970` имеет approved TRAIN document exposure. Не independent evaluation |
| `mfava_paired_human.jsonl` | 2 /6 | `mfava000925`, `mfava000940`: historical TRAIN inputs |
| `mfava_paired_our_gold.jsonl` | те же2 inputs /5 C1 spans | Альтернативный **наш approved reference**, не новые люди/не A↔B |
| `mfava_human_train_ready.jsonl` | 4 /12 | High-priority future human augmentation queue; **не используется** в silver experiment и не final TRAIN approval |

v19 рассматривал все267 Russian source rows: historical report хранит258 donor
documents,26 clean bases и212 вставленных mFAVA donor spans. Новая exact exposure
проверка фиксирует доступные approved-TRAIN matches; legacy per-example donor
ledger, все старые CV folds/checkpoints/selection reads полностью не
восстановлены. Поэтому **установленных independent probe pairs =0**, даже если
у отдельного pair нет exact-ID TRAIN hit. За пределами gold1200 ≠ без exposure.

Prospective source reference для нового guide:
[`docs/mfava-reference-v6.md`](../mfava-reference-v6.md). Original six types
`entity/relation/invented/contradictory/unverifiable/subjective` и исходные tag
boundaries сохраняются; type accuracy с семью нашими классами — null, crosswalk
не подбирался. Это новый справочник, **не исторический reviewer guide**, не
исправление gold по predictions и не доказательство человеческого agreement.

## 7. RuFacts: weak signal, не boundary gold

6236 source pairs =4677+1559 подтверждены census/QC. Поля адаптера явно:
`evidence`, `claim`, `evidence_facts`, `claim_facts`, binary `label`.
`evidence_facts` индексируют evidence, `claim_facts` — claim; end-exclusive
переводится в inclusive только после independent supplied-text equality.
Короткие fact-unit ranges (медиана **2 chars**) не соответствуют границам
ошибочного утверждения/клаузы.

Дополнительный CI field-wise audit подтвердил **539+168=707 явно декодируемых
исходных claim units**: **706** coordinate/text-valid, **1** invalid (upstream
val). Median2/min1/max15 chars. Evidence units отдельно **174+46=220**,
coordinate/text-valid220; они не ошибочные фрагменты ответа. Это source-unit
счётчики до whole-pair/duplicate rejection, не число human boundary labels.

Strict whole-pair QC сохранил539+167=706 weak claim units; он исключил732+237
записей с non-JSON fact strings, один invalid coordinate/text record и3+1
duplicates. Отдельный field-wise audit имеет724 unparseable `claim_facts`
fields и936 `evidence_facts` fields; это перекрывающиеся поля/строки, их
нельзя складывать с whole-pair отказами. **Наличие дополнительных units внутри
недекодируемых strings не установлено**:707 не сертификат полноты таких полей.
Неparseable строки не заменяются пустыми/clean, Python `eval` и старый
coordinate clamp не используются. Пройденный coordinate check не делает
очень короткую fact unit target boundary gold или unrestricted TRAIN.

`weak_fact_units`, `weak_evidence_fact_units`, `weak_pair_label` отделены от
`spans=[]` и роли `weak_candidate_classification_only_NOT_boundary_gold`.
Supported silver loader отвергает этот источник как boundary targets.
Организаторские права и точная annotator/generation процедура остаются
ограничением. **В завершённом supplement47504236560 RuFacts не был admitted
или использован в fit.** Это не утверждение о последующем Phase S:
отдельное approval после coordinate-first CI47511311367 разрешает ровно1000
SHA-pinned TRAIN-only weak pairs для preregistered .1/.2/.3 research arms.
Ни boundary-gold admission, ни свободные права на распространение, ни product
promotion из этого не следуют.

## 8. RAGTruth MT: полный bundle ≠ семантически проверенный перевод

Завершённый original Actions run
[46279155125](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/46279155125),
attempt1@`830ebd7257b5853b687615db3c9bb0e2f63a124f`, SUCCESS. Восстановлен
artifact15318805116 `ragtruth-ru`; все **6 translation jobs** SUCCESS.
Перевод **не перезапускался**.

- Bundle SHA `f7c3873e86827f9f2c8177c1d3146d6eb856f6c25d57cfa0cc51a5cc269c3e21`.
  **24 649 planned /24 649 unique actual** keys, missing0/unplanned0/errors0;
  progress24 649, engine `hf-nllb` для всех ключей.
- Recovered `data_ru.jsonl`, `original_en.jsonl`, `plan.json`, `progress.json`,
  `verify.json` побайтно совпадают с tracked artifacts. 7664/7664 responses
  присутствуют, 2696 planned documents,14 289 исходных span hints.
- **12 103/14 289** имеют algorithmic `verified` flag; **2186** unverified.
  Из verified **7373** используют fuzzy methods. Это не human Russian labels.
  Два ответа имеют Cyrillic share<.6 — флаг, не автоматический semantic verdict.
- SHA256(pair_id)-ranked32 sample зафиксирован независимо от quality flags;
  audit публикует только mechanical/script/transfer flags. Human semantic
  translation agreement и Russian-human-verified span count — **null**.
  Никакого «32 примера проверены людьми» или «0 semantic ошибок» не заявляется.
- `translate_ragtruth_actions.py` теперь делает atomic/conflict-rejecting
  union bundle. Тесты на authored fixtures: empty/partial/duplicate shard не
  стирает прежний bundle; malformed/conflicting key fail-closed без изменения
  старых gzip bytes. Исторический complete bundle не пересоздавался.

**Не смешивать два RU набора:** старый Dataset — Google piecewise MT,
6000positive+1500negative /7830 spans (описание от15.11.2026); Actions — NLLB
whole-field MT,7664positive /14 289 transfers. Завершённый silver.20 эксперимент
фиксированно использовал первый; новый Phase S не повторяет этот MT arm.
EN human origin не «передаёт» статус human RU его переводам.
Прежние README backtranslation/similarity и `verified:true` — не новый
независимый semantic sample review.

## 9. Отдельный research registry, численные измерения и незакрытые условия

После успешного QC отдельный
[`auxiliary_registry_v6_approval.json`](../../data/auxiliary_registry_v6_approval.json)
закрепил output manifest SHA
**`9e0472adced9776259594487e91cbdf11382bb0a6d4930a3983f375367cbd010`**,
QC/quarantine SHA, probe-lock и каждый output. Это отдельный research sidecar,
не замена `freeze_evidence.json`, TRAIN/VAL или labels.

| Изолированный output | Pairs /spans | Запрещённых H/VAL overlaps | Разрешение |
|---|---:|---:|---|
| `silver_train.jsonl` | 750 /785;600positive+150negative | **0** | Один isolated weak-MT TRAIN experiment; source weight.20 |
| `mfava_human_train_ready.jsonl` | 4 /12 | **0** | Future queue, не текущий fit/final approval |
| `mfava_probe.jsonl` | 2 /6 | **0** | Frozen exposure-qualified model–human diagnostic |
| `mfava_paired_human.jsonl` | 2 /6 | **0** | Historical TRAIN diagnostic |
| `mfava_paired_our_gold.jsonl` | 2 /5 | **0** | Тот же diagnostic input, другой reference |

[`load_auxiliary_registry`](../../tools/training_registry.py) принимает только
два указанных research purpose; проверяет approval/parent/output/QC/quarantine/
lock SHA, roles, inclusive bounds/text/duplicates, bytes/counts, regular-file и
symlink/hardlink guards. Путь `--auxiliary-registry` сам по себе не разрешение.
В этом историческом supplement scope произвольные extras, RuFacts boundary
targets и final campaign retrain были запрещены. Новый parallel research
использует **другое** committed approval/loader и отдельный Phase-S protocol;
старый registry не расширялся задним числом.

Протокол до measurement:
[plan@9ae42b3](https://github.com/Igorr112323/Smarty_Chumkov/blob/9ae42b35c4830615fa1b17c2c2f0d972a3e01846/data/auxiliary_experiment_v6_plan.json),
[public preregistration](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7435643724).
Неизменённые encoder /five per-token channels /candidate extractor /evaluator /
IoU≥.5 /greedy matcher /`\S+` token universe /estimator /decoder /policy α=.1.
Свежий same-data control и +silver.20, exact independent refit каждого forest
в отдельном процессе, full raw VAL matrices и FP/FN tables независимо от знака
эффекта. α0 reference — **тот же fixed policy**, не тождествен ранее отдельно
оптимизированному native lexical baseline F1=.4406779661. Fraction/threshold/
alpha search отсутствует; нет автоматического promotion.

<!-- experiment-results-start -->
### Численный результат CI47504236560: silver rejected, не финальная кампания

Run SUCCESS подтверждает выполнение протокола, **не** прохождение quality goal.
Control fresh estimator точно воспроизвёл текущий forest; отдельные процессы
повторили exact control и exact silver weights. Sklearn→stdlib prediction
parity max_abs **0.0 /0.0**. Пять token channels сохранены. CI:
[985 passed /0 skipped /0 failures](v6-auxiliary-evidence/feature-semantics.json),
только authored feature/offset/regression fixtures, не human annotation quality.

| Фиксированный arm на VAL150 /49 gold spans | Span TP /FP /FN | Precision | Recall | SpanF1 | TokenFPR |
|---|---|---:|---:|---:|---:|
| same-data fresh control, α=.1 | **26 /44 /23** | .3714285714 | .5306122449 | **.4369747899** | .2984034833 |
| control +750 weak MT pairs, source weight.20 | **25 /44 /24** | .3623188406 | .5102040816 | **.4237288136** | .2914368650 |
| unchanged lexical α0, **same fixed ensemble policy** | 24 /47 /25 | .3380281690 | .4897959184 | .4000000000 | .2882438316 |

**Silver ΔSpanF1=−.0132459764 (−1.3246 pp)**; ΔTP−1/FP0/FN+1;
ΔTokenFPR=−.0069666183. Zero gold recovered; одна прежняя TP больше не
обнаружена: VAL `rusci000083`, gold index0, type`number`. Gold/reference/split
не изменяются. Native lexical best из прежнего CI47484708744 — .4406779661
(26/43/23), это другой operating point, не выдаётся за α0 cell выше.

Полные matrices (tuple **TP /FP /FN /TN**, span TN не определён):

| Arm | Span | Token | Pair existence | Frozen fragment-candidate universe |
|---|---|---|---|---|
| control | 26 /44 /23 /N/A | 1085 /1028 /434 /2417 | 38 /32 /8 /72 | 26 /44 /59 /1245 |
| +silver.20 | 25 /44 /24 /N/A | 1038 /1004 /481 /2441 | 37 /32 /9 /72 | 25 /44 /60 /1245 |
| α0 reference | 24 /47 /25 /N/A | 1023 /993 /496 /2452 | 37 /32 /9 /72 | 24 /47 /61 /1242 |

Fragment universe1374, out-of-universe predictions0 для всех arms; token
negative denominator3445. Все denominators, формулы, raw rates и coordinate-only
FP/FN case ledger сохранены в исходном experiment JSON, без округления.

| Gold family | Control TP /FN | Silver TP /FN |
|---|---:|---:|
| number | 8 /1 | **7 /2** |
| entity | 3 /2 | 3 /2 |
| contradiction | 3 /6 | 3 /6 |
| temporal | 1 /2 | 1 /2 |
| scope | 0 /1 | 0 /1 |
| omission | 1 /0 | 1 /0 |
| unsupported_addition | 10 /11 | 10 /11 |

FP по **predicted** family одинаковы у обоих arms: number11, entity1,
unsupported_addition32, прочие0. Это не подмена FP разбиением по gold типу.
Alpha0 reference имеет number11/entity1/unsupported_addition35 FP; его полные
FN/FP tables также сохранены.

Training denominator:2584 approved parent +неизменённые2001 old synthetic
microclaims; silver750 добавлен только второму arm. Original matrix79 989
candidates /8819 positive; добавлено54 958 /1365 positive. Original effective
weight sum18 186.67017128292; silver1348.179710433189. Weight.20 — множитель
источника до прежней pair-balancing/positive weighting формулы, **не** обещание
20% effective sample weight. Параметры и α/decoder/thresholds не искались.

**Вывод только для этой ячейки:** на фиксированном operating point silver не
восстанавливает ни одного FN и теряет одну number TP при том же span FP.
Меньший TokenFPR не компенсирует потерю SpanF1. Domain/MT/boundary-style mismatch
— возможные, но отдельно не проверенные причины; один arm не доказывает
бесполезность других fractions. Ни guide, ни labels по этому результату не
менялись. Candidate **rejected /не promoted**, runtime/default не заменены.

### Численный original-human mFAVA diagnostic

Тот же **неизменённый** ensemble, head SHA `8a57d1a1…5b99fe`, encoder
`0c9bc782…2cf0`. Одна предсказанная последовательность повторно сравнивается
с двумя references для historical paired inputs, без повторного model inference
ради смены labels. Raw original-human boundaries не расширялись до C1.

| Cohort /reference | Pairs /gold spans | Span TP /FP /FN | Precision /Recall /F1 | Token TP /FP /FN /TN |
|---|---:|---:|---|---:|
| outside-all-gold1200 → original human | 2 /6 | **1 /0 /5** | 1.0 /.1666666667 /**.2857142857** | 17 /0 /24 /174 |
| historical TRAIN paired → original human | 2 /6 | 1 /0 /5 | 1.0 /.1666666667 /.2857142857 | 11 /2 /48 /182 |
| **те же** historical TRAIN inputs → our approved C1 gold | 2 /5 | 1 /0 /4 | 1.0 /.2 /.3333333333 | 11 /2 /51 /179 |

Pair existence matrices у всех трёх cells:1 /0 /1 /0. Здесь **нет negative
pairs**, frozen zero-denominator pair FPR=0 не интерпретируется как доказанная
специфичность. Fragment matrices соответственно1/0/4/52 (universe57),
1/0/9/57 и1/0/10/56 (universe67); out-of-universe predictions0. Полные raw
span/token/pair/fragment metrics — в human probe JSON. Source-six vs product-seven
type accuracy — null, не ошибочно усреднённая сопоставимая accuracy.

Обе outside-gold пары имеют подтверждённую v19/TRAIN exposure; **independent
pairs=0**. На n=2 и при prior exposure это диагностическое наблюдение низкой
полноты на original-human boundaries — tiny exposure-qualified **directional recall signal**, **не independent generalization score**,
не human A↔B agreement, не причина подогнать human labels к C1/model output.
Human **A/B agreement=null /не измерено**.

[Terminal research receipt](../../data/auxiliary_experiment_v6_receipt.json)
помечает эту фиксированную ячейку завершённой и не разрешает повтор ради
улучшения результата. `check_plan`/manual workflow теперь отказывают **до
corpus read/model assembly** при наличии receipt. Исходный plan@9ae42b3 и его
SHA не обновлялись после метрик; новые metadata errata не переписывают
preregistration. Дополнительная study требует отдельного preregistration,
не повторного запуска frozen probe. Нового **blind/held acceptance** или
V5control не было. Автоматические PR `acceptance-32`/`semantic-dev`/benchmark
checks неизменённого runtime — отдельные engineering regressions, **не** новый
слепой контроль, не held quality и не замена исходного V5control receipt.
<!-- experiment-results-end -->

### Покрытие дополнения A–F

| Пункт | Сделано / измерено | Ограничение, которое не закрыто флагом SUCCESS |
|---|---|---|
| A | Каталог всех29 source paths, происхождение/права/история, normalized overlaps, all267 mFAVA mappings,102-ID regression | Current-held3 и exact extra50 не выделены из исторической union; часть прав/lineage неизвестна |
| B | Единый strict converter + authored regressions; CI bounds/text/duplicates/lengths; подтверждённые archived v26 exclusive offsets; **0 prohibited overlaps** во всех5 output files | Не все исходники прошли QC; source metadata correction не означает admission архивных512 |
| C | Primary human-field/blob identity,267 Russian pairs; исходные шесть типов; outside2 model–human F1 **.2857142857**; на отдельных paired2 inputs human F1 **.2857142857** vs our-gold **.3333333333** | n=2 в каждом diagnostic cohort, independent0;793 full-span claim и права/annotator guide не полностью проверены |
| D | 6236 pairs,707 decoded claim units/706 valid, median2; strict separate weak roles, organizer rights явны | Неparseable fact strings неизвестны; RuFacts не boundary gold и не admitted **в этот supplement fit**; последующий Phase S имеет отдельное weak-only approval |
| E | 6 successful shards,24649/24649 bundle,0 missing; fixed32 mechanical sample; atomic merge regressions | Human semantic translation agreement **null**, RU labels только MT weak |
| F | Отдельный approved research registry; fixed silver.20 experiment, fresh control и2 exact independent refits, raw VAL/FP-FN; **ΔF1−.0132459764** | Silver rejected, не promotion; human A/B agreement **null**. Этот receipt сам не разрешает final campaign; последующее parallel разрешение не является human-review acceptance |

### Что остаётся открытым

- Реальные независимые A/B, исходный guide/cohort/exposure ledger, arbitration
  и before/after/reason/SHA gold log. Нельзя заменить их model–human probe.
- Точная регрессия **current-held3 v19 documents** и current-extra50 membership:
  нужны version-specific public opaque metadata, не новый held read.
- Полный **793 human spans** source claim, individual mFAVA annotator protocol
  и primary license, локальная ruSciFact/parquet provenance и corpus rights.
- Семантическая human проверка deterministic MT sample; mechanical completeness
  и скриптовые флаги её не закрывают.
- Reviewed-gold-only repeat и genuine int8/TorchScript+batching speed repair
  не закрыты. Новый parallel scope не требует ждать A/B для research fit,
  но не заменяет reviewed-gold acceptance. Требование **5–10k synthetic**
  относится к отдельным6000 Phase-P pairs, а не старым2001 baseline microclaim
  pairs или750 MT pairs. TRAIN-only OOF, четыре отдельно измеряемые lexical
  families и combined training/VAL selection/freeze относятся к отдельному
  [Phase-S report](v6-parallel-front.md#4-численные-contribution-experiments),
  не к отрицательному silver supplement выше.

После review приоритет: **reviewed gold > original human mFAVA > silver >
synthetic**. Другие source fractions требуют отдельных CI preregistrations и
независимых refits. Итоговая V6 приёмка пока не достигнута; ни отрицательный
silver эффект, ни маленький exposure-qualified probe не доказывают
«.50 недостижимо» или contractual4.7 conclusion. Held остаётся закрытым;
V5control47491083237 не повторяется и не переносится на изменённый runtime.
PR50 остаётся draft, main не merge.
