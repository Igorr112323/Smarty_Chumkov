# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-28T22:59:01Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 200 |
| переведено и записано пар | 168 |
| отброшено пар | 32 |
| спанов всего | 200 |
| спанов перенесено (verified) | 168 |
| спанов unverified | 32 |
| из перенесённых — низкая уверенность (fuzzy < 0.75) | 16 |
| доля перенесённых | 84.00% |
| методы сопоставления | {"exact": 54, "fuzzy_local": 73, "casefold": 8, "normalized": 3, "fuzzy": 30} |
| нечёткие совпадения, медиана score | 0.8657 |
| отношение длин документ ru/en, медиана | 0.247 |
| отношение длин ответ ru/en, медиана | 1.002 |
| ответов с долей кириллицы < 0.6 | 0 |
| ответов с долей кириллицы < 0.85 | 5 |
| движки | [{"shard": 0, "engine": "hf-nllb", "chars": 277786, "items": 273, "seconds": 1661.7, "chars_per_second": 167.2, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.7}]}, {"shard": 1, "engine": "hf-nllb", "chars": 252451, "items": 208, "seconds": 2116.3, "chars_per_second": 119.3, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 3.2}]}] |

## Почему пары отброшены

- ответ не переведён: 32

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Baseless Info: 15
- Evident Conflict: 10
- Subtle Conflict: 4
- Subtle Baseless Info: 3

## Примеры для ручной проверки (60 из 168)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Evident Baseless Info | fuzzy_local | 0.7891 | such as the gay couple emojis, which could potentially lead to discrimination against LGBTQ individuals. | например, эмоджи геев-паров, что может привести к дискриминации ЛГБТ-людей |
| 2 | Evident Baseless Info | fuzzy_local | 0.95 | but later reconciled | но позже примирилась |
| 3 | Evident Baseless Info | exact | 1.0 | 438 days | 438 дней |
| 4 | Evident Baseless Info | fuzzy_local | 0.9863 | message from the Rev. Al Sharpton | послание от преподобного. Аль Шарптон |
| 5 | Subtle Baseless Info | fuzzy_local | 0.8966 | 1986 film "Pretty in Pink" | фильма "Прекрасная в розовом |
| 6 | Evident Conflict | exact | 1.0 | on April 18-19 and 25-26 | 18-19 и 25-26 апреля |
| 7 | Evident Baseless Info | fuzzy_local | 0.9906 | Hernandez's lawyers argued that he had witnessed the shooting, but the murder had been committed by two of his friends. However, the jury did not believe this a | Адвокаты Эрнандеза утверждали, что он был свидетелем стрельбы, но убийство было совершено двумя его друзьями |
| 8 | Evident Conflict | fuzzy_local | 0.8219 | Hernandez faces life in prison without parole | ему грозит пожизненный срок в тюрьме без условно-досрочного заключения |
| 9 | Evident Conflict | fuzzy_local | 0.9829 | Pope Francis is the first Pope to publicly use the word "genocide" in connection with the Armenian massacre | Папа Франциск - первый папа, публично использующий слово "геноцид" в связи с армянской резкой |
| 10 | Evident Conflict | fuzzy_local | 0.9944 | He was transported to Presbyterian Hospital and later transferred to The Children's Hospital of Philadelphia | Его перевезли в пресвитерианскую больницу, а позже перевезли в детскую больницу Филадельфии |
| 11 | Evident Conflict | fuzzy_local | 0.7613 | Tony Romo was criticised for a lacklustre performance as host. | Тони Ромо, был раскритикован за неблагоприятную работу в качестве ведущего |
| 12 | Evident Conflict | fuzzy_local | 0.9714 | The cause of his dehydration was attributed to his busy schedule and not drinking enough water. | Причиной его обезвоживания стал его занятый график и недостаточный уровень питьевой воды |
| 13 | Subtle Baseless Info | fuzzy | 0.8421 | "Pretty in Pink" | Прекрасная в розовом |
| 14 | Subtle Baseless Info | fuzzy_local | 0.775 | using his power to seek personal benefits | использовании своей власти для личных выгод |
| 15 | Evident Baseless Info | fuzzy | 0.9434 | fleeing the scene. | бежать с места преступления |
| 16 | Evident Baseless Info | exact | 1.0 | Clinton-Kaine | Клинтон-Кайн |
| 17 | Subtle Conflict | exact | 1.0 | Host Drew Carey found it amusing | Ведущий Дрю Кэрри нашел это забавным |
| 18 | Evident Baseless Info | exact | 1.0 | The White House has defended the agreement, saying it is a better option than the alternative of military action. | Белый дом защитил соглашение, заявив, что это лучший вариант, чем альтернатива военной операции. |
| 19 | Evident Baseless Info | fuzzy_local | 0.9405 | are allowing doctors to practice medicine without passing traditional medical exams | врачам практиковать медицину без прохождения традиционных медицинских экзаменов |
| 20 | Evident Baseless Info | exact | 1.0 | The town's mayor, Chet Olson, was re-elected the day before the tornado hit, and his home was among those destroyed | Мэр города, Чет Олсон, был переизбран за день до торнадо, и его дом был среди разрушенных |
| 21 | Evident Conflict | fuzzy_local | 0.7191 | two sons are recovering from critical illnesses | два сына выздоровели от тяжелых заболеваний |
| 22 | Evident Conflict | fuzzy_local | 0.7451 | contestant Manuela Arbelaez | правильная" Мануэла Арбелез |
| 23 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 24 | Subtle Conflict | exact | 1.0 | virtual format | виртуальный формат |
| 25 | Evident Conflict | fuzzy | 0.8163 | was a former student at the Madrassa. | бывшим студентом в Мадрасе |
| 26 | Subtle Conflict | fuzzy_local | 0.6885 | A fan created a parody trailer | создал пародический трейлер |
| 27 | Evident Baseless Info | fuzzy | 0.9 | hypothermia | гипотермии |
| 28 | Evident Conflict | exact | 1.0 | and injury. | и травмы. |
| 29 | Evident Conflict | exact | 1.0 | A Delaware father | Отец Делавэрского штата |
| 30 | Subtle Baseless Info | fuzzy | 0.7917 | analyzed extensively | широко проанализирована |
| 31 | Subtle Conflict | exact | 1.0 | 20,000 people died during the forced evacuation | 20 000 человек погибли во время вынужденной эвакуации |
| 32 | Evident Baseless Info | exact | 1.0 | kidnappings | похищения |
| 33 | Evident Conflict | exact | 1.0 | the officer was able to use a tactic to stop Valencia without harming him. | офицер смог использовать тактику, чтобы остановить Валенсию, не причинив ему вреда. |
| 34 | Evident Conflict | casefold | 1.0 | while Vergara wants to use them to have children | в то время как Вергара хочет использовать их для рождения детей |
| 35 | Evident Conflict | fuzzy_local | 0.7843 | injured two suspects | ранили двух подозреваемых |
| 36 | Subtle Baseless Info | casefold | 1.0 | Anne's diary remains a powerful symbol of hope and resilience | дневник Анны остается мощным символом надежды и стойкости |
| 37 | Evident Baseless Info | exact | 1.0 | premieres on April 1st, | премьера 1 апреля, |
| 38 | Evident Baseless Info | fuzzy_local | 0.9737 | was dating the sister of Hernandez's fiancée. | встречался с сестрой невесты Эрнандеза |
| 39 | Evident Conflict | exact | 1.0 | February 7, 2022. | 7 февраля 2022 года. |
| 40 | Evident Conflict | fuzzy_local | 0.7907 | Pedro Hernandez, has been deemed mentally unfit to stand trial | Педро Эрнандес, был признан психически непригодным для суда |
| 41 | Evident Baseless Info | exact | 1.0 | accidentally triggered an alarm in the cargo hold | случайно вызвал тревогу в грузовом складе |
| 42 | Evident Conflict | exact | 1.0 | The UK Foreign Office | Министерство иностранных дел Великобритании |
| 43 | Evident Baseless Info | exact | 1.0 | 64-year-old | 64-летний |
| 44 | Subtle Baseless Info | fuzzy_local | 0.8814 | the song has endured for over 40 years | песня продержалась более 40 лет |
| 45 | Evident Conflict | fuzzy_local | 0.8732 | killing von Wiese-Mack in a fit of rage | убийстве фон Визе-Мак в приступе |
| 46 | Evident Conflict | fuzzy | 0.8889 | more limited | более ограниченной |
| 47 | Evident Baseless Info | fuzzy_local | 0.6557 | he was adrift for 20 days | он был на отплыве в течение 20 дней |
| 48 | Evident Baseless Info | exact | 1.0 | Whedon and Goddard deny the accusations. | Уэдон и Годдард отрицают обвинения. |
| 49 | Evident Baseless Info | fuzzy | 0.8696 | and DNA testing. | и ДНК-тестов |
| 50 | Evident Conflict | fuzzy_local | 0.9782 | Farage, however, does not intend to accept the offer and instead proposes a duel with words on a TV show before the general election | Фараж не намерен принять предложение и вместо этого предлагает дуэль с словами в телешоу перед всеобщими выборами |
| 51 | Evident Conflict | exact | 1.0 | five men and four women | пять мужчин и четыре женщины |
| 52 | Evident Baseless Info | exact | 1.0 | where they allegedly planned to join ISIS | где они якобы планировали присоединиться к ИГИЛ |
| 53 | Evident Conflict | fuzzy | 0.7778 | unsophisticated | несложным |
| 54 | Evident Baseless Info | fuzzy_local | 0.9749 | The defense argues that Tsarnaev's brother, who was also involved in the bombing, was the mastermind behind the attack and that Tsarnaev should not receive the  | утверждает, что брат Царнаева, который также участвовал в взрыве, был главным автором атаки и что Царнаев не должен получать смертную казнь |
| 55 | Evident Conflict | exact | 1.0 | A total of 131 people were affected, with 70% of them being unvaccinated. | В общей сложности 131 человек пострадали, 70% из них не были вакцинированы. |
| 56 | Subtle Baseless Info | fuzzy_local | 0.8406 | also made international headlines. | также стал международными заголовками |
| 57 | Evident Baseless Info | fuzzy | 0.9118 | a 7-foot-tall giraffe at the Dallas Zoo | 7-футовая жирафа в зоопарке Далласа |
| 58 | Evident Conflict | exact | 1.0 | Three women, including Keonna Thomas of Philadelphia, were charged with attempting to join ISIS this week. | Три женщины, в том числе Кионна Томас из Филадельфии, были обвинены в попытке присоединиться к ИГИЛ на этой неделе. |
| 59 | Evident Baseless Info | fuzzy_local | 0.8438 | that his original girlfriend wasn't interested in attending prom. | что его первоначальная подруга не заинтересована в посещении бал |
| 60 | Subtle Conflict | casefold | 1.0 | unique blend of poetry | Уникальная смесь поэзии |

## Примеры unverified (30)

| тип | английский спан | подсказка перевода |
|---|---|---|
| Evident Conflict | No Blue Bell Ice Cream Is Linked to Infections in Patients | Никакой мороженый "Blue Bell" не связывает с инфекциями у пациентов |
| Subtle Conflict | another fallen | еще один упал |
| Evident Baseless Info | "The Twilight Zone," "The Outer Limits," | "Зона Тверь", "Внешние границы", |
| Evident Baseless Info | 50-year-old | 50 лет |
| Subtle Conflict | racially motivated act | расово мотивированное действие |
| Subtle Conflict | for four days | в течение четырех дней |
| Evident Baseless Info | forced into marriage | принужденный к браку |
| Evident Conflict | gay employee | гей-работник |
| Evident Conflict | has white supremacist gang tattoos | имеет татуировки белых группировок |
| Subtle Baseless Info | "Pretty in the Pink" | "Красивая в розовом" |
| Subtle Baseless Info | "Pretty in Pink" | "Красивая в розовом" |
| Subtle Baseless Info | 1986 film "Pretty in Pink" | 1986 фильм "Прекрасная в розовом" |
| Evident Baseless Info | she posted a video on social media showing her being subjected to harassment while walking down the street. In the video, a group of men can | В видео можно увидеть группу мужчин, которые следили за и издевались над Уомаком, делая непристойные комментарии и спрашивая, будет ли она в |
| Evident Baseless Info | including Entertainer of the Year. | В том числе и "Забавник года". |
| Evident Baseless Info | who are not their first choice |  |
| Evident Conflict | The Richards, who lost their 8-year-old son, Martin, and their 7-year-old daughter, Jane, |  |
| Evident Baseless Info | The crash occurred around 12:30 AM local time, |  |
| Evident Conflict | Both were remembered by their colleagues as kind, dedicated, and passionate about their work. |  |
| Subtle Conflict | have responded to 13,000 calls for help |  |
| Evident Baseless Info | The prosecution argues that Hernandez was motivated to kill Lloyd because he was angry that Lloyd had talked to his sister, and that he used |  |
| Evident Baseless Info | The defense argues that Hernandez was not involved in the murder and that the prosecution's case is based on circumstantial evidence. |  |
| Evident Baseless Info | In response to the backlash |  |
| Evident Conflict | other celebrities who have handled stressful situations with grace and dignity, such as Katie Hopkins, |  |
| Evident Baseless Info | former US Senator |  |
| Evident Conflict | to amputate her foot. |  |
| Evident Conflict | The family had been on the run for over 15 years, |  |
| Evident Conflict | She also recounted how Tsarnaev, who was captured days after the bombing, had apologized to her husband during his hospitalization. |  |
| Evident Baseless Info | 3 men featured in the 2-minute ad |  |
| Evident Baseless Info | 30 years after the original. |  |
| Evident Baseless Info | Houda, now owns her own business |  |

