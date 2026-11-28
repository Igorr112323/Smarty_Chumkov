# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-28T21:46:54Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 120 |
| переведено и записано пар | 120 |
| отброшено пар | 0 |
| спанов всего | 146 |
| спанов перенесено (verified) | 135 |
| спанов unverified | 11 |
| доля перенесённых | 92.47% |
| методы сопоставления | {"exact": 42, "fuzzy_local": 59, "casefold": 5, "normalized": 3, "fuzzy": 26} |
| нечёткие совпадения, медиана score | 0.8657 |
| отношение длин документ ru/en, медиана | 0.712 |
| отношение длин ответ ru/en, медиана | 0.997 |
| ответов с долей кириллицы < 0.6 | 0 |
| ответов с долей кириллицы < 0.85 | 5 |
| движки | [{"shard": 0, "engine": "hf-nllb", "chars": 149210, "items": 164, "seconds": 859.5, "chars_per_second": 173.6, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.6}]}, {"shard": 1, "engine": "hf-nllb", "chars": 149206, "items": 163, "seconds": 903.0, "chars_per_second": 165.2, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.6}]}] |

## Почему пары отброшены

- отброшенных пар нет

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Conflict: 3
- Evident Baseless Info: 3
- Subtle Baseless Info: 3
- Subtle Conflict: 2

## Примеры для ручной проверки (60 из 135)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Evident Baseless Info | fuzzy_local | 0.955 | this disillusionment stemmed from a combination of factors, including poverty, unemployment, and a sense of exclusion from mainstream American society | это разочарование было вызвано сочетанием факторов, включая нищету, безработицу и чувство исключения из общества |
| 2 | Evident Conflict | fuzzy_local | 0.8525 | West Brom, and Sunderland all secured valuable points in their respective matches | Вест Бром и Сандтерленд, все обеспечили ценные очки в своих матчах |
| 3 | Evident Baseless Info | exact | 1.0 | 438 days | 438 дней |
| 4 | Evident Baseless Info | fuzzy_local | 0.9863 | message from the Rev. Al Sharpton | послание от преподобного. Аль Шарптон |
| 5 | Subtle Baseless Info | fuzzy | 0.8421 | "Pretty in Pink" | Прекрасная в розовом |
| 6 | Evident Conflict | exact | 1.0 | April 18 and 19 | 18 и 19 апреля |
| 7 | Evident Baseless Info | fuzzy_local | 0.9737 | was dating the sister of Hernandez's fiancée. | встречался с сестрой невесты Эрнандеза |
| 8 | Evident Conflict | fuzzy_local | 0.8219 | Hernandez faces life in prison without parole | ему грозит пожизненный срок в тюрьме без условно-досрочного заключения |
| 9 | Evident Conflict | fuzzy_local | 0.9829 | Pope Francis is the first Pope to publicly use the word "genocide" in connection with the Armenian massacre | Папа Франциск - первый папа, публично использующий слово "геноцид" в связи с армянской резкой |
| 10 | Evident Baseless Info | fuzzy_local | 0.9032 | suspect's vehicle was found abandoned at the scene | подозреваемого был найден заброшен на месте преступления |
| 11 | Subtle Baseless Info | exact | 1.0 | He will be remembered for his talent, dedication, and enduring legacy in the entertainment industry. | Он будет запоминаться за свой талант, преданность и долговечное наследие в индустрии развлечений. |
| 12 | Evident Conflict | fuzzy_local | 0.8611 | Hernandez's boss, Robert Kraft, lied to him | босс Эрнандеса Роберт Крауфт о том |
| 13 | Evident Baseless Info | exact | 1.0 | kidnappings | похищения |
| 14 | Evident Conflict | exact | 1.0 | A total of 131 people were affected, with 70% of them being unvaccinated. | В общей сложности 131 человек пострадали, 70% из них не были вакцинированы. |
| 15 | Subtle Conflict | exact | 1.0 | embarrassment | смущение |
| 16 | Evident Baseless Info | exact | 1.0 | The White House has defended the agreement, saying it is a better option than the alternative of military action. | Белый дом защитил соглашение, заявив, что это лучший вариант, чем альтернатива военной операции. |
| 17 | Evident Conflict | fuzzy_local | 0.6667 | five people in Kansas have died | но пять человек |
| 18 | Subtle Baseless Info | fuzzy_local | 0.7885 | causing concern for nearby residents and businesses | вызывая беспокойство у жителей и предприятий |
| 19 | Evident Baseless Info | fuzzy | 0.8696 | and DNA testing. | и ДНК-тестов |
| 20 | Evident Conflict | fuzzy_local | 0.8302 | The Supreme Court eventually granted her citizenship | В конце концов Верховный суд предоставил ей гражданство |
| 21 | Evident Conflict | fuzzy | 0.96 | was arrested before her trip | был арестован до поездки |
| 22 | Evident Conflict | fuzzy_local | 0.7191 | two sons are recovering from critical illnesses | два сына выздоровели от тяжелых заболеваний |
| 23 | Evident Baseless Info | fuzzy_local | 0.9714 | Elijah Kelley, who has also worked with artists like Michael Jackson and Whitney Houston. | Элиджа Келли, который также работал с такими артистами, как Майкл Джексон и Уитни Хьюстон |
| 24 | Evident Baseless Info | exact | 1.0 | They were charged with terrorism offenses and are believed to have been recruited by ISIS. | Их обвиняют в террористических преступлениях и считают, что их набрали ИГИЛ. |
| 25 | Evident Conflict | fuzzy_local | 0.8923 | carrying her own coffin during her funeral | несла свой гроб во время похорон |
| 26 | Subtle Conflict | fuzzy_local | 0.6286 | for four days | на четыре дня |
| 27 | Evident Conflict | fuzzy | 0.8696 | no one has been charged with the crime | никто не был обвинен в преступлении |
| 28 | Evident Conflict | fuzzy_local | 0.7907 | Pedro Hernandez, has been deemed mentally unfit to stand trial | Педро Эрнандес, был признан психически непригодным для суда |
| 29 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 30 | Evident Baseless Info | casefold | 1.0 | Don McLean's "American Pie" turned 44 years old in 2021 | "Американский пирог" Дона Маклиана исполнился 44 лет в 2021 году |
| 31 | Evident Conflict | fuzzy_local | 0.6667 | quiet and normal student | тихого и нормального студента |
| 32 | Evident Baseless Info | fuzzy | 0.9577 | found by a passerby on Friday, April 9th | найден прохожим в пятницу, 9 апреля |
| 33 | Evident Baseless Info | fuzzy_local | 0.9412 | He managed to survive for 66 days by using a makeshift mast and sail to catch fish and collect rainwater. | Он сумел выжить 66 дней, используя приспособленный маст и паруса, чтобы ловить рыбу и собирать дождевую воду |
| 34 | Subtle Baseless Info | fuzzy_local | 0.9254 | passengers were shaken by the experience. | пассажиры были потрясены этим опытом |
| 35 | Subtle Baseless Info | fuzzy | 0.85 | sold at auction | проданы на аукционе |
| 36 | Subtle Baseless Info | fuzzy_local | 0.8333 | Katie held up well under the spotlight | Кэти хорошо держалась под |
| 37 | Evident Conflict | exact | 1.0 | his wife | его жена |
| 38 | Evident Baseless Info | fuzzy_local | 0.9906 | Hernandez's lawyers argued that he had witnessed the shooting, but the murder had been committed by two of his friends. However, the jury did not believe this a | Адвокаты Эрнандеза утверждали, что он был свидетелем стрельбы, но убийство было совершено двумя его друзьями |
| 39 | Subtle Baseless Info | fuzzy_local | 0.9381 | raising questions about the possibility of justice for the Patz family. | поднимает вопросы о возможности правосудия для семьи Пэтц |
| 40 | Evident Conflict | fuzzy_local | 0.9714 | The cause of his dehydration was attributed to his busy schedule and not drinking enough water. | Причиной его обезвоживания стал его занятый график и недостаточный уровень питьевой воды |
| 41 | Subtle Conflict | casefold | 1.0 | unique blend of poetry | Уникальная смесь поэзии |
| 42 | Evident Conflict | fuzzy_local | 0.8219 | Hernandez faces life in prison without parole | ему грозит пожизненный срок в тюрьме без условно-досрочного заключения |
| 43 | Evident Baseless Info | exact | 1.0 | setting a record for most birdies in a single round with 15 | установив рекорд для большинства птиц в одном раунде с 15 |
| 44 | Evident Conflict | fuzzy | 0.8657 | accidentally gave away a car to a contestant | случайно подарила машину участнику |
| 45 | Subtle Baseless Info | casefold | 1.0 | despite the presence of international forces in the country. | несмотря на присутствие международных сил в стране. |
| 46 | Evident Conflict | exact | 1.0 | on April 18-19 and 25-26 | 18-19 и 25-26 апреля |
| 47 | Subtle Baseless Info | fuzzy | 0.7568 | handled the spotlight well | хорошо справлялась с акцентами внимания |
| 48 | Subtle Baseless Info | fuzzy_local | 0.8966 | 1986 film "Pretty in Pink" | фильма "Прекрасная в розовом |
| 49 | Subtle Baseless Info | fuzzy_local | 0.7952 | using his position for personal gain | использует свою должность для личных выгод |
| 50 | Evident Baseless Info | fuzzy_local | 0.6857 | for five days | в море пять дней |
| 51 | Evident Baseless Info | exact | 1.0 | Despite the challenges of fame and her husband's infidelities, Cynthia remained loyal to John and wrote two books about their marriage. | Несмотря на трудности, связанные с славой и измены мужа, Синтия оставалась верной Джону и написала две книги о их браке. |
| 52 | Evident Baseless Info | fuzzy_local | 0.9881 | has prompted the Anne Frank House to issue a corrected statement regarding the date of her passing | побудило Дом Анны Франк выпустить исправленное заявление относительно даты ее смерти |
| 53 | Evident Conflict | exact | 1.0 | Three women, including Keonna Thomas of Philadelphia, were charged with attempting to join ISIS this week. | Три женщины, в том числе Кионна Томас из Филадельфии, были обвинены в попытке присоединиться к ИГИЛ на этой неделе. |
| 54 | Evident Conflict | fuzzy | 0.8333 | Titanic's doomed voyage in 1912 | Титаника в 1912 году |
| 55 | Evident Conflict | exact | 1.0 | A Delaware father | Отец Делавэрского штата |
| 56 | Evident Conflict | exact | 1.0 | February 7, 2022. | 7 февраля 2022 года. |
| 57 | Evident Baseless Info | fuzzy_local | 0.95 | but later reconciled | но позже примирилась |
| 58 | Subtle Baseless Info | fuzzy_local | 0.7234 | due to previous failed attempts | с провальными попытками |
| 59 | Evident Conflict | fuzzy | 0.8571 | Somali-Canadian | Сомалиско-канадские |
| 60 | Evident Conflict | exact | 1.0 | The UK Foreign Office | Министерство иностранных дел Великобритании |

## Примеры unverified (11)

| тип | английский спан | подсказка перевода |
|---|---|---|
| Evident Conflict | No Blue Bell Ice Cream Is Linked to Infections in Patients | Никакой мороженый "Blue Bell" не связывает с инфекциями у пациентов |
| Subtle Conflict | another fallen | еще один упал |
| Evident Baseless Info | "The Twilight Zone," "The Outer Limits," | "Зона Тверь", "Внешние границы", |
| Evident Baseless Info | 50-year-old | 50 лет |
| Subtle Conflict | racially motivated act | расово мотивированное действие |
| Evident Baseless Info | forced into marriage | принужденный к браку |
| Evident Conflict | gay employee | гей-работник |
| Evident Conflict | has white supremacist gang tattoos | имеет татуировки белых группировок |
| Subtle Baseless Info | "Pretty in the Pink" | "Красивая в розовом" |
| Subtle Baseless Info | "Pretty in Pink" | "Красивая в розовом" |
| Subtle Baseless Info | 1986 film "Pretty in Pink" | 1986 фильм "Прекрасная в розовом" |

