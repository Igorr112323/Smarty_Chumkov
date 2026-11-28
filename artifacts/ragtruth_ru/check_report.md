# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-28T21:26:14Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 60 |
| переведено и записано пар | 60 |
| отброшено пар | 0 |
| спанов всего | 75 |
| спанов перенесено (verified) | 22 |
| спанов unverified | 53 |
| доля перенесённых | 29.33% |
| методы сопоставления | {"normalized": 3, "exact": 11, "fuzzy": 6, "casefold": 2} |
| нечёткие совпадения, медиана score | 0.85 |
| отношение длин документ ru/en, медиана | 0.628 |
| отношение длин ответ ru/en, медиана | 0.662 |
| ответов с долей кириллицы < 0.6 | 0 |
| ответов с долей кириллицы < 0.85 | 2 |
| движки | [{"shard": 0, "engine": "hf-nllb", "chars": 138921, "items": 164, "seconds": 1539.3, "chars_per_second": 90.2}] |

## Почему пары отброшены

- отброшенных пар нет

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Conflict: 19
- Evident Baseless Info: 17
- Subtle Baseless Info: 11
- Subtle Conflict: 6

## Примеры для ручной проверки (22 из 22)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Subtle Baseless Info | normalized | 1.0 | the song has endured for over 40 years | песня выдержала более 40 лет |
| 2 | Subtle Baseless Info | fuzzy | 0.85 | sold at auction | проданы на аукционе |
| 3 | Evident Baseless Info | exact | 1.0 | for five days | в течение пяти дней |
| 4 | Subtle Conflict | exact | 1.0 | embarrassment | смущение |
| 5 | Evident Conflict | exact | 1.0 | They plan to teach again | Они планируют снова учить |
| 6 | Evident Baseless Info | casefold | 1.0 | they claim their marriage works due to their shared values and love for each other | они утверждают, что их брак работает из-за их общих ценностей и любви друг к другу |
| 7 | Evident Baseless Info | exact | 1.0 | April 11th | 11 апреля |
| 8 | Subtle Conflict | exact | 1.0 | her desire | ее желание |
| 9 | Subtle Baseless Info | fuzzy | 0.7917 | analyzed extensively | широко проанализирована |
| 10 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 11 | Evident Conflict | fuzzy | 0.8657 | accidentally gave away a car to a contestant | случайно подарила машину участнику |
| 12 | Evident Baseless Info | exact | 1.0 | Senator Elizabeth Warren | Сенатор Элизабет Уоррен |
| 13 | Evident Baseless Info | exact | 1.0 | where they allegedly planned to join ISIS | где они якобы планировали присоединиться к ИГИЛ |
| 14 | Evident Conflict | normalized | 1.0 | She was arrested on March 26 | Она была арестована 26 марта |
| 15 | Evident Baseless Info | exact | 1.0 | 438 days | 438 дней |
| 16 | Subtle Conflict | casefold | 1.0 | unique blend of poetry | Уникальная смесь поэзии |
| 17 | Evident Baseless Info | fuzzy | 0.9254 | a 7-foot-tall giraffe at the Dallas Zoo | 7-футовая жирафа в зоопарке Даллас |
| 18 | Evident Conflict | normalized | 1.0 | sisters did not survive past February 7, | сестры не выжили после 7 февраля |
| 19 | Evident Baseless Info | exact | 1.0 | premieres on April 1st, | премьера 1 апреля, |
| 20 | Subtle Baseless Info | fuzzy | 0.8169 | handled the spotlight well | хорошо справилась с центром внимания |
| 21 | Evident Baseless Info | fuzzy | 0.75 | April 4th | В апреле |
| 22 | Evident Baseless Info | exact | 1.0 | 2012 | 2012 год |

## Примеры unverified (30)

| тип | английский спан | подсказка перевода |
|---|---|---|
| Evident Conflict | February 7, 2022. | 7 февраля 2022 года. |
| Evident Baseless Info | has prompted the Anne Frank House to issue a corrected statement regarding the date of her passing | побудила Дом Анны Франк выпустить исправленное заявление относительно даты ее смерти |
| Evident Conflict | believed to have died before February 7 | считается, что умер до 7 февраля. |
| Subtle Baseless Info | Anne's diary remains a powerful symbol of hope and resilience | Дневник Анны остается мощным символом надежды и стойкости |
| Subtle Baseless Info | Her diary remains a powerful symbol of her resilience and a reminder of the horrors of the Holocaust. | Ее дневник остается мощным символом ее стойкости и напоминанием о ужасах Холокоста. |
| Evident Conflict | His net worth was estimated to be $2.1 billion. | Его чистая стоимость оценивалась в 2,1 миллиарда долларов. |
| Evident Baseless Info | he was adrift for 20 days | Он пробыл в отдыхе 20 дней. |
| Evident Baseless Info | He managed to survive for 66 days by using a makeshift mast and sail to catch fish and collect rainwater. | Он сумел выжить 66 дней, используя приспособленный маст и плавный корабль, чтобы ловить рыбу и собирать дождевую воду. |
| Evident Conflict | Three women, including Keonna Thomas of Philadelphia, were charged with attempting to join ISIS this week. | Три женщины, в том числе Кионна Томас из Филадельфии, были обвинены в попытке присоединиться к ИГИЛ на этой неделе. |
| Evident Conflict | was arrested before her trip | была арестована до поездки |
| Evident Baseless Info | The move has sparked controversy, with some calling it an invasion of privacy and others arguing that it is necessary to protect cows, | Этот шаг вызвал споры, некоторые называли его вторжением в частную жизнь, а другие утверждали, что необходимо защищать коровы, |
| Evident Conflict | injured two suspects | раненые двое подозреваемых |
| Evident Conflict | FBI agents and task force officers injured two people | Агент ФБР и сотрудники спецназа ранили двух человек |
| Evident Conflict | No Blue Bell Ice Cream Is Linked to Infections in Patients | Никакой мороженый "Blue Bell" не связывает с инфекциями у пациентов |
| Evident Conflict | five people in Kansas have died | В Канзасе погибли пять человек. |
| Evident Baseless Info | Additionally, the fact that the statement was about a sensitive topic like sexual assault may impact the legal approach. | Кроме того, тот факт, что заявление касалось такой чувствительной темы, как сексуальное насилие, может повлиять на юридический подход. |
| Evident Conflict | injured 5 people | 5 человек пострадали |
| Evident Baseless Info | This is the second explosion at the plant in 6 years. | Это второй взрыв на заводе за 6 лет. |
| Subtle Conflict | Host Drew Carey found it amusing | Ведущий Дрю Кэрри нашел это забавным |
| Evident Conflict | contestant Manuela Arbelaez | соперница Мануэла Арбелес |
| Evident Conflict | five men and four women | пять мужчин и четыре женщины |
| Evident Baseless Info | believed to be linked to Islamic State (ISIS) extremists | предполагается, что они связаны с экстремистами Исламского государства (ИГИЛ) |
| Evident Conflict | The UK Foreign Office | Министерство иностранных дел Великобритании |
| Evident Baseless Info | They were charged with terrorism offenses and are believed to have been recruited by ISIS. | Их обвиняют в террористических преступлениях и считают, что их набрали ИГИЛ. |
| Subtle Conflict | another fallen | еще один упал |
| Subtle Baseless Info | using his position for personal gain | используя свое положение для личных выгод |
| Subtle Baseless Info | using his power to seek personal benefits | использует свою силу для личных выгод |
| Subtle Baseless Info | causing concern for nearby residents and businesses | вызвавшее беспокойство для близлежащих жителей и предприятий |
| Evident Baseless Info | The town's mayor, Chet Olson, was re-elected the day before the tornado hit, and his home was among those destroyed | Мэр города, Чет Олсон, был переизбран за день до торнадо, и его дом был среди разрушенных |
| Subtle Conflict | unidentified buyer | неидентифицированный покупатель |

