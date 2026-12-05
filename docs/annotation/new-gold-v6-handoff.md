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
Importer создаёт candidate TRAIN sidecar+agreement+audit, не выполняет
автоматического corpus admission. [План приоритетной ассимиляции](new-gold-v6-assimilation.md)
и [strict schema](new-gold-v6.schema.json) готовы. Старый review200 остаётся
отдельным процессом; его точный external cohort не предоставлен. Здесь
исключены все current-parent inputs и current1400unit microclaims, prior TRAIN
source-document/MT exposure раскрыт. Human-reviewed source не превращается
в независимую оценку обучения.

## Отдельные входы в новый model study

Тот же preparation CI зафиксировал gold-only551pairs/213spans
(549RusHallu-origin+2safe existing mFAVA; C1/C1U/P1, **не новая human разметка**)
и filtered800synthetic/600spans (200clean+600single errors). Они находятся в
`registry/` и имеют отдельные SHA в approval; не входят в reviewer A/B inputs
как ответы/подсказки. Preparation не измерял модель, не открывал held.
