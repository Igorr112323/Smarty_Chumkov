# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-29T14:51:43Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 7664 |
| переведено и записано пар | 7364 |
| отброшено пар | 300 |
| спанов всего | 13823 |
| спанов перенесено (verified) | 11687 |
| спанов unverified | 2136 |
| из перенесённых — низкая уверенность (fuzzy < 0.75) | 1201 |
| доля перенесённых | 84.55% |
| методы сопоставления | {"exact": 3607, "fuzzy_local": 5555, "casefold": 448, "normalized": 491, "fuzzy": 1471, "fuzzy_global": 107, "nearest": 8} |
| нечёткие совпадения, медиана score | 0.8696 |
| отношение длин документ ru/en, медиана | 1.007 |
| отношение длин ответ ru/en, медиана | 1.0 |
| ответов с долей кириллицы < 0.6 | 2 |
| ответов с долей кириллицы < 0.85 | 37 |
| движки | [] |

## Почему пары отброшены

- документ не переведён: 194
- ответ не переведён: 106

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Conflict: 947
- Evident Baseless Info: 875
- Subtle Baseless Info: 283
- Subtle Conflict: 31

## Примеры для ручной проверки (60 из 11687)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Evident Conflict | exact | 1.0 | the provided data does not specify the exact opening and closing hours. | предоставленные данные не указывают точные часы открытия и закрытия. |
| 2 | Evident Baseless Info | fuzzy_local | 0.9691 | some reviewers have noted that the service can be slow, particularly during busier times | некоторые рецензенты отметили, что служба может быть медленной, особенно в более оживленные времена |
| 3 | Subtle Baseless Info | exact | 1.0 | Kate Middleton | Кейт Миддлтон |
| 4 | Evident Conflict | fuzzy_local | 0.7586 | varying hours for each day. | разными часами для каждого дня |
| 5 | Evident Conflict | fuzzy_local | 0.6667 | trendy | модное |
| 6 | Evident Baseless Info | fuzzy_local | 0.95 | with options for vegetarians and vegans. | с вариантами для вегетариантов и веганов |
| 7 | Evident Conflict | normalized | 1.0 | 1983 | 1983 г |
| 8 | Evident Conflict | normalized | 1.0 | Chick-fil-A is open Monday through Saturday from 6:30 am to 10:30 pm | Chick-fil-A открыт с понедельника по субботу с 6:30 до 10:30 вечера |
| 9 | Evident Baseless Info | exact | 1.0 | every day of the week | каждый день недели |
| 10 | Evident Conflict | fuzzy_local | 0.8571 | the business does not offer adoption services | компания не предлагает услуги по усыновлению |
| 11 | Evident Baseless Info | fuzzy_local | 0.9086 | 5. Add any additional decorative elements: Depending on the type of joint and your desired design, you may want to add decorative elements such as carvings or i | 5. Добавьте дополнительные декоративные элементы: в зависимости от типа сустава и желаемого дизайна, вы можете добавить декоративные элементы, такие как резьбы  |
| 12 | Evident Baseless Info | fuzzy_local | 0.7222 | seafood dishes | и морепродукты |
| 13 | Evident Conflict | fuzzy_local | 0.6875 | atmosphere is casual and inviting | Атмосфера спокойная и приятная |
| 14 | Evident Baseless Info | casefold | 1.0 | but the owner promises to maintain the same level of quality and service at the new spot. | но владелец обещает сохранить тот же уровень качества и обслуживания на новом месте. |
| 15 | Evident Conflict | fuzzy_local | 0.7692 | use validated parking options | воспользоваться проверенными параметрами парковки |
| 16 | Evident Baseless Info | fuzzy_local | 0.8333 | Mexican cuisine | мексиканскую кухню |
| 17 | Evident Baseless Info | exact | 1.0 | The best viewing times were between midnight and 4 am local time. | Лучшие часы просмотра были между полуночью и 4 утра по местному времени. |
| 18 | Evident Baseless Info | fuzzy_local | 0.961 | 6. Remove the aluminum foil after about 2 hours and continue roasting until the skin is crispy and golden brown. | 6. Вынесите алюминиевую фольгу через 2 часа и продолжайте печь, пока кожа не станет хрупкой и золотисто-коричневой |
| 19 | Evident Conflict | exact | 1.0 | outdoor seating. | на открытом воздухе. |
| 20 | Evident Conflict | fuzzy_local | 0.9286 | casual gatherings, events, and parties | случайных собраний, мероприятий и вечеринки |
| 21 | Subtle Baseless Info | exact | 1.0 | After cooking, let the eggs cool down to room temperature before refrigerating them. | После приготовления яйца, прежде чем охладить, пусть охлаждаются до комнатной температуры. |
| 22 | Subtle Baseless Info | fuzzy_local | 0.7627 | by soaking sesame seeds in water and blending them with water. | молоко, просочив семена сеза в воду и смешивая их с водой |
| 23 | Evident Baseless Info | fuzzy | 0.9756 | customers appreciate the attention to detail and commitment to quality made by the owners. | клиенты ценят внимание к деталям и приверженность к качеству, оказанные владельцами |
| 24 | Evident Baseless Info | exact | 1.0 | the option to create your own pizza with various toppings. | возможность создать свою собственную пиццу с различными топинг-запасами. |
| 25 | Evident Conflict | fuzzy_local | 0.7273 | Friends and family | Друзья и |
| 26 | Subtle Baseless Info | fuzzy | 0.9032 | semi-professional football player | полупрофессионального футболиста |
| 27 | Evident Baseless Info | fuzzy_local | 0.6883 | it is recommended to ask for a progress report from your child's teacher once every two weeks to keep informed about their academic performance. | рекомендуется раз в две недели запрашивать от учителя ребенка отчет о ходе обучения, чтобы быть в курсе его успешной |
| 28 | Evident Conflict | fuzzy_local | 0.8333 | intimate atmosphere | интимную атмосферу |
| 29 | Evident Conflict | fuzzy_local | 0.8462 | open seven days a week | работает семь дней в неделю |
| 30 | Subtle Baseless Info | exact | 1.0 | °F | °F |
| 31 | Evident Conflict | fuzzy | 0.9515 | with backing from influential figures like Elon Musk. | поддержку влиятельных деятелей, таких как Илон Маск |
| 32 | Evident Baseless Info | fuzzy | 0.75 | intimate | интимная |
| 33 | Evident Conflict | fuzzy_local | 0.8134 | The business offers parking facilities such as street parking, validated lot parking, and valet parking. | Компания предлагает парковочные услуги, такие как уличная парковка, проверенная парковка и парковка |
| 34 | Subtle Conflict | exact | 1.0 | The restaurant is open Tuesday through Saturday from 5pm to 10pm and Sunday from 5pm to 9pm, with happy hour specials available during certain hours. | Ресторан открыт с вторника по субботу с 17:00 до 22:00 и в воскресенье с 17:00 до 21:00, с специальными часами счастливого времени в определенные часы. |
| 35 | Evident Baseless Info | exact | 1.0 | For more detailed information, you may want to consult other resources or refer to the instructions provided with your specific grill model. | Для получения более подробной информации вы можете обратиться к другим ресурсам или ознакомиться с инструкциями, приведенными в конкретной модели гриля. |
| 36 | Subtle Baseless Info | fuzzy | 0.9531 | Give your dog a gentle bath to keep their coat clean and healthy | Дайте собаке нежную ванну, чтобы ее пальто было чистым и здоровым |
| 37 | Evident Baseless Info | fuzzy_local | 0.8696 | as well as its friendly service. | дружественный сервис |
| 38 | Evident Baseless Info | exact | 1.0 | offers music. | предлагает музыку. |
| 39 | Evident Baseless Info | fuzzy | 0.8333 | music. | музыку |
| 40 | Evident Baseless Info | exact | 1.0 | 150 | 150 |
| 41 | Evident Conflict | fuzzy_local | 0.9398 | from 8:00 AM to 8:00 PM on Friday and Sunday. | с 8:00 до 20:00 в пятницу и воскресенье |
| 42 | Evident Baseless Info | fuzzy_local | 0.6897 | is wheelchair accessible | доступ к инвалидному кресле |
| 43 | Evident Conflict | exact | 1.0 | Elvis Presley | Элвис Пресли |
| 44 | Evident Baseless Info | fuzzy_local | 0.725 | some customers have had positive experiences with the staff being friendly and helpful | некоторые клиенты имеют положительные опыт, когда персонал оказывает дружелюбность и |
| 45 | Evident Baseless Info | casefold | 1.0 | but the outcomes were different due to his fame and wealth. | но результаты были разными из-за его славы и богатства. |
| 46 | Evident Conflict | exact | 1.0 | According to several sources, | По некоторым источникам, |
| 47 | Evident Baseless Info | fuzzy | 0.8205 | beautiful ocean views | прекрасный океан |
| 48 | Subtle Baseless Info | fuzzy_local | 0.8669 | The cooled wort is transferred to a fermentation vessel, where yeast is added to convert the sugars into alcohol through fermentation. | охлажденный сорняк переносится в сосуд для ферментации, где добавляется дрожь, чтобы превратить сахар в алкоголь путем ферментации |
| 49 | Evident Baseless Info | exact | 1.0 | Video guides showing what each skill move looks like are available at the top of the relevant page. | Видео-показатели, показывающие, как выглядит каждый шаг навыков, доступны в верхней части соответствующей страницы. |
| 50 | Evident Baseless Info | fuzzy_local | 0.9213 | baking at 300°F for 2 hours. | запечь на температуре 300°F в течение 2 часов |
| 51 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 52 | Subtle Baseless Info | exact | 1.0 | They are also available in different colors and styles to suit individual preferences. | Они также доступны в разных цветах и стилях, чтобы соответствовать индивидуальным предпочтениям. |
| 53 | Subtle Baseless Info | fuzzy | 0.96 | portions are generous | порции щедры |
| 54 | Evident Baseless Info | fuzzy | 0.8642 | all made with fresh ingredients | все изготовленные с свежими ингредиентами |
| 55 | Evident Baseless Info | exact | 1.0 | There are several positive reviews of the business on Google. | В Google есть несколько положительных отзывов о бизнесе. |
| 56 | Evident Conflict | fuzzy_local | 0.9474 | great spot for both casual and upscale dining experiences. | отличным местом для случайных и роскошных ужинов |
| 57 | Subtle Baseless Info | fuzzy_local | 0.6667 | poach it for 3-5 minutes. | течение 3-5 минут |
| 58 | Evident Baseless Info | exact | 1.0 | The reason for these executions is believed to be due to Kim's desire to maintain control and suppress dissent | По мнению экспертов, причина этих казней связана с желанием Ким сохранить контроль и подавить инакомыслие. |
| 59 | Evident Conflict | exact | 1.0 | They are open from 7am to 9:30pm on weekdays and 7am to 10pm on weekends | Они открыты с 7 утра до 21:30 в рабочие дни и с 7 утра до 10 вечера в выходные дни. |
| 60 | Evident Conflict | fuzzy_local | 0.6815 | * Contribution limits are higher than a traditional IRA, with a maximum contribution of $18,000/year plus an additional $6,000 for those 50 or older.
* No incom | Roth IRA по сравнению с 401 ((k): Преимущества Roth IRA: * Пределы вклада выше традиционной IRA, с максимальным взносом в 18 000 долларов в год плюс дополнитель |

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
| Evident Baseless Info | 3 men featured in the 2-minute ad | 3 мужчины, которые появились в двухминутной рекламе |
| Evident Baseless Info | causing an explosion that released radiation into the air. | В результате взрыва выбросилось излучение в воздух. |
| Evident Baseless Info | and the fire has been extinguished | и будет погашен огонь, |
| Evident Baseless Info | has been extinguished, | выключен, |
| Evident Baseless Info | glamorized | впечатляющий |
| Evident Baseless Info | it is hidden beneath layers of earth and debris | Он скрыт под земляной и мусоровой поверхностью. |
| Evident Baseless Info | Following the Rolling Stone article, UVA admitted to never having expelled a student for sexual assault and instituted a zero-tolerance poli | Вслед за статьей Rolling Stone UVA призналась, что никогда не исключала студента за сексуальное насилие и в дальнейшем ввела политику нулево |
| Evident Baseless Info | Rolling Stone's article sparked a conversation about the issue, leading UVA to implement a zero-tolerance policy on sexual assault. The arti | В статье Rolling Stone была спровоцирована дискуссия по этому вопросу, что привело к тому, что UVA внедрила политику нулевой толерантности в |
| Evident Baseless Info | Meanwhile, a survey conducted by the Washington Post reveals that nearly half of college women have experienced unwanted sexual advances or  | Между тем, опрос, проведенный Washington Post, показывает, что почти половина студенток пережила нежелательные сексуальные достижения или ко |
| Evident Baseless Info | Survivors and advocates are concerned that the retraction may discourage others from coming forward, but the article has sparked a necessary | Выжившие и защитники опасаются, что отступление может оттолкнуть других от выступления, но статья вызвала необходимое обсуждение о сексуальн |
| Evident Baseless Info | Paddy Power has apologized | Пэдди Пауэр извинился. |
| Evident Baseless Info | which felt out of place | Что чувствовал не на месте |
| Subtle Baseless Info | escaped suspect in Tulsa, Oklahoma | Убежавший подозреваемый в Тулсе, Оклахома |
| Evident Baseless Info | deputies remain on duty. | Депутаты остаются на дежурстве. |
| Subtle Baseless Info | between late-night hosts | между поздней ночной гостиной |
| Evident Conflict | urged laws | настоятельные законы |

