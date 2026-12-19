# Передача новым человеческим рецензентам — V6/250

**Пакеты готовы; разметка не выполнена.**250новых input pairs/250разных
normalized documents:125controlled RusHallu-document variations (25scope,
negation,number,entity,exact-clean) +125upstream natural RAG-generated answers
после MT. Это не250native Russian human-written answers, не independent VAL.

- Sole [CI47520037661](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47520037661),
  attempt1@`4cbee20793a8a8961c349ca0c28f80b95a8683d8`, SUCCESS,
  job145674081604. [До-dispatch регистрация](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7438000217).
  Первый HTTP dispatch422 без required reason **не создал run**; REST подтвердил0,
  единственный принятый dispatch47520037661, не повтор эксперимента.
- Private artifact **15932751322**, `v6-next-preparation`,2 682 256bytes,
  SHA256 GitHub archive `8d0ddb076a00684bb16d6f1d84f2eea9250f364d4858c1af1122dc66ad1549d6`.
  [Открыть artifact](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47520037661/artifacts/15932751322).
  Retention до **2027-03-05T12:30:44Z** — куратору сохранить в защищённом
  хранилище раньше истечения; expiry не разрешает генерировать другой cohort.
- Внутри — **`new-human-250-packets.zip`**, SHA
  `4dfc92a56478d2b76cd91aa30192ae7ffbbf04b4a3eeb3d32c63bc7d032a7585`.
  Cohort SHA `704ba536e67a170b5154afcb659d9b5cf692ff72ad0199b450148ffea839425e`;
  guide SHA `d7d60d367542b80467fa0749d34504f793f2d58d5d0f66233b7a1c87fca9db38`.
  [Public250input-hash manifest](../reports/v6-next-evidence/v6-next-prepare.json),
  [successful-CI approval](../../data/v6_next_preparation_approval.json).

## Координатору

1. Скачайте artifact из авторизованного GitHub-доступа, проверьте SHA. Сохраните
   original без редактирования. Не публикуйте тексты в issues/chat; source/MT/
   underlying rights ограничивают передачу уполномоченным research reviewers.
2. Распакуйте nested ZIP. **A/** только человеку A, **B/** только человеку B.
   Не отдавайте reviewer файл `curator-only-source-lineage.json`, второй проход,
   training registry, weak spans или model predictions. A/B порядок разный,
   состав и input hashes одинаковы. Source descriptions не дают intended labels.
3. В каждой папке готовы `guide.md`, `items.jsonl`, `annotations.template.jsonl`,
   `reviewer.template.json`, `packet.json` и offline **`annotator.html`**.
   Открыть HTML локально, загрузить items; выделять фрагменты ответа, назначать
   тип и rationale, сохранять complete/uncertain, регулярно скачивать свой JSONL.
   Resume — загрузить только свой предыдущий JSONL. UI не делает network calls,
   не содержит модели и не хранит тексты после закрытия вкладки.
4. Рецензенты читают guide и работают независимо без LLM.250кейсов каждому.
   Pending/uncertain не clean. Full guide/types/inclusive code-point boundaries
   и exact slices проверяются CI. Аннотации заканчиваются **перед** арбитражем.
5. В `reviewer.template.json` поставить реальный reviewer_id,method=`human`,
   честные blindness/independence attestations и ссылку на подтверждение.
   После полного прохода вычислить `pass_sha256` от фактического JSONL; только
   после получения двух seals сравнивать/передавать арбитру.

## Формат handback / CI import

Человеческие файлы пока **не получены**. Не выдумывать reviewer identity,
independence, labels, agreement или arbitration ради заполнения отчёта.
`tools/new_human_v6.py` принимает pinned bundle manifest, не меняет approved TRAIN.
Схематическая структура **не готовый заполненный manifest**:

- schema=`v6-new-human-import-v1`, `packet_directory` — contained relative path
  к исходной A-папке с неизменёнными items/guide/packet.json;
- для `--mode validate`: `pass={file,sha256}` — реальная рабочая копия A или B;
- для `--mode compare/propose`: `A`/`B`, каждый с `pass={file,sha256}` и
  `metadata={file,sha256}`, два разных пути/человека. В метаданных cohortSHA,
  guideSHA, passSHA и реальные декларации;
- для propose при разногласиях: `arbitration.decisions={file,sha256}`,
  `.metadata={file,sha256}` с actual arbiter identity, two pass seals и
  decisionsSHA. Каждая decision явно pin A/B beforeSHA,inputSHA,final spans,
  reason_code/reason. Все разногласия, без удаления трудных кейсов.

Все реальные import/compare/propose — **через отдельный manual CI**, с pinned
реальными supplied files. Отсутствующий вход не подменяется пустым/машинным.
Importer создаёт quarantine/data proposal+agreement+audit, не выполняет
автоматического corpus admission. [План приоритетной ассимиляции](new-gold-v6-assimilation.md)
и [strict schema](new-gold-v6.schema.json) готовы. Старый review200 остаётся
отдельным процессом; его точный external cohort не предоставлен. Здесь
исключены все current-parent inputs и current1400unit microclaims, prior TRAIN
source-document/MT exposure раскрыт. Human-reviewed source не превращается
в независимую оценку обучения.

## UI-проверка и готовый CI-вход для реального handback

**Offline UI проверен настоящим Chrome в CI**
[47522531029](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47522531029),
attempt1@`ab86d4b0ec1f522d5bd8a17fcec35fe571da25f7`, job145681849859
`annotation-ui-fixtures`, SUCCESS. На **авторских, не корпусных** входах
проверены Unicode/emoji inclusive offsets, запрет overlapping/half-surrogate
выделений, явный clean, pending/uncertain не как clean, download→strict Python
validator→resume, отсутствие сетевых запросов и отображение source как текста,
а не HTML. Original UI/cohort/guide bytes не менялись, preparation не повторялась.
Это не проверка250реальных заданий человеком, не A/B agreement и не usability
сертификат. Системный перевод строк/ручная правка не разрешены; при несовпадении
exact inclusive slice импорт обязан остановиться, а не подрезать координаты.

`train.yml` теперь имеет **отдельный** component=`new-human-v6`, использующий
[workflow](../../.github/workflows/new-human-v6.yml) и
[строгий transport](../../tools/new_human_v6_transport.py). Он **не запущен**:
реальных human files/идентификаторов/заполненного transport record пока нет.
Старый component=`gold-review-v6`/review200 не переиспользуется как новый250.

После получения реально заполненных файлов куратор отдельно согласует их
защищённую доставку в same-repository Actions artifact с именем
`v6-new-human-handback-…`. Source run должен быть successful manual attempt1;
никакого автоматического выбора latest artifact или чтения другого repository.
В artifact — исходная неизменённая packet-папка, полный pass/metadata A и B,
при наличии arbitration files и bundle manifest формата выше. В публичный Git
не помещать тексты/людские passes, только **маленький metadata record**
`data/reviews/v6-new/transport.json`, проверяемый
[transport schema](new-gold-v6-transport.schema.json):

- `schema=v6-new-human-transport-v1`, `repository` — фактический текущий repo;
- реальные `run_id`, `artifact_id`, `artifact_name`, SHA фактического GitHub ZIP;
- contained `bundle_manifest_file` и SHA фактического manifest;
- `purpose=new250_human_handback_TRAIN_candidate_only`.

Только при наличии этих действительных supplied данных запускать **один**
manual `train.yml` на текущей ветке с component=`new-human-v6`,
review_mode=`validate`/`compare`/`propose`, review_bundle_manifest=путь к record,
reason=явное назначение. Default `preflight` для старого200не подставляется
автоматически. Validate допускает рабочий pending/uncertain файл, но не admission;
compare требует двух полных независимых seals; propose — полного арбитража.

CI до чтения labels проверяет origin/run/artifact/digest, размер, отсутствие
ZipSlip/symlinks/duplicates, manifest SHA; затем strict importer проверяет
каждый input SHA, approved cohort/guide, offsets, полный состав, human attestations
и arbitration. Публикуется не текст в issues, а project artifact с candidate
results/audit. Ни validation PASS, ни candidate file **не меняют approved TRAIN**,
не выполняют fit/inference и не разрешают held. Отсутствующие реальные данные
не подменяются шаблонами, вымышленными людьми или модельной разметкой.

## Отдельные входы в новый model study

Тот же preparation CI зафиксировал gold-only551pairs/213spans
(549RusHallu-origin+2safe existing mFAVA; C1/C1U/P1, **не новая human разметка**)
и filtered800synthetic/600spans (200clean+600single errors). Они находятся в
`registry/` и имеют отдельные SHA в approval; не входят в reviewer A/B inputs
как ответы/подсказки. Preparation не измерял модель, не открывал held.


## Обязательное followup для proposal rebuild

К mode=`propose` добавлен [sealed reference/allocation followup contract](new-gold-v6-allocation-proposal.md).
В bundle нужны pinned original `reference_snapshot` и `allocation_proposal` из
отдельного successful-CI proposal artifact; optional реальный pre-label curator
decision. Без решения куратора **все250 остаются unassigned**, не TRAIN250.
После arbitration автоматически считаются exact-reference diff и observed
annotation discrepancy с отдельными human/weak/new/no-reference denominators;
полный private before_A/before_B/after/reason log сохраняется. При решении —
только150TRAIN candidates и100reserved exposed audit, всё ещё **не admitted**.
Проект100independent-eval научно желателен, но на этой exposed когорте недостижим;
ни cohort/guide/source locks, ни approved TRAIN/VAL от подготовки не меняются.
