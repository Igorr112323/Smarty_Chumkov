# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-29T13:56:36Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 7664 |
| переведено и записано пар | 6801 |
| отброшено пар | 863 |
| спанов всего | 12835 |
| спанов перенесено (verified) | 10166 |
| спанов unverified | 2669 |
| из перенесённых — низкая уверенность (fuzzy < 0.75) | 1055 |
| доля перенесённых | 79.21% |
| методы сопоставления | {"exact": 3193, "fuzzy_local": 4692, "casefold": 403, "normalized": 456, "fuzzy": 1340, "fuzzy_global": 74, "nearest": 8} |
| нечёткие совпадения, медиана score | 0.8689 |
| отношение длин документ ru/en, медиана | 1.006 |
| отношение длин ответ ru/en, медиана | 0.999 |
| ответов с долей кириллицы < 0.6 | 2 |
| ответов с долей кириллицы < 0.85 | 33 |
| движки | [] |

## Почему пары отброшены

- ответ не переведён: 669
- документ не переведён: 194

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Baseless Info: 1162
- Evident Conflict: 1033
- Subtle Baseless Info: 437
- Subtle Conflict: 37

## Примеры для ручной проверки (60 из 10166)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Evident Baseless Info | fuzzy_local | 0.9133 | Locals and visitors alike appreciate the restaurant's central location on State Street, making it easy to stop by while exploring the area. Some patrons have ex | Местные жители и посетители ценят центральное расположение ресторана на Госстрите, что позволяет легко остановиться, пока вы будете исследовать район |
| 2 | Evident Baseless Info | fuzzy_local | 0.8842 | their menu includes vegan and gluten-free options | в меню входят веганские и безглютенные варианты |
| 3 | Subtle Baseless Info | exact | 1.0 | Kate Middleton | Кейт Миддлтон |
| 4 | Evident Conflict | fuzzy_local | 0.8 | the restaurant does not have a dedicated parking lot | в ресторане нет специальной парковки |
| 5 | Evident Conflict | fuzzy | 0.8235 | valet parking available. | парковка для служащих |
| 6 | Evident Baseless Info | normalized | 1.0 | WiFi | WiFi |
| 7 | Subtle Baseless Info | exact | 1.0 | Some visitors have noted that the service can be slow, | Некоторые посетители отметили, что служба может быть медленной, |
| 8 | Evident Conflict | fuzzy_local | 0.9593 | from 10 am to 9 pm on weekdays and until 8 pm on weekends. | с 10 до 9 вечера в рабочие дни и до 8 вечера в выходные дни |
| 9 | Evident Conflict | fuzzy | 0.8889 | WiFi is available | WiFi доступно |
| 10 | Subtle Baseless Info | fuzzy_local | 0.7089 | for a classic margherita or a meat-topped masterpiece | классическую маргариту или мясо, у |
| 11 | Evident Baseless Info | fuzzy | 0.9756 | freight forwarding, and transportation management. | перевозку грузов и управление транспортом |
| 12 | Evident Conflict | exact | 1.0 | open Wednesday through Sunday, with extended hours on Friday and Saturday. | открыты с среды по воскресенье, с продленным рабочим днем в пятницу и субботу. |
| 13 | Subtle Baseless Info | exact | 1.0 | According to customer reviews, the restaurant has a casual ambiance, | По мнению клиентов, ресторан имеет казуальную атмосферу, |
| 14 | Evident Baseless Info | casefold | 1.0 | but the owner promises to maintain the same level of quality and service at the new spot. | но владелец обещает сохранить тот же уровень качества и обслуживания на новом месте. |
| 15 | Evident Baseless Info | normalized | 1.0 | they do have music | у них есть музыка |
| 16 | Evident Baseless Info | fuzzy_local | 0.8333 | Mexican cuisine | мексиканскую кухню |
| 17 | Evident Baseless Info | exact | 1.0 | The best viewing times were between midnight and 4 am local time. | Лучшие часы просмотра были между полуночью и 4 утра по местному времени. |
| 18 | Subtle Baseless Info | fuzzy_local | 0.6818 | for added moisture. | для дополнительной влаги |
| 19 | Subtle Baseless Info | fuzzy_local | 0.8571 | friendly and welcoming atmosphere | дружелюбную и приветливую атмосферу |
| 20 | Evident Baseless Info | exact | 1.0 | "Ctrl + Shift + Delete" | "Ctrl + Shift + Delete" |
| 21 | Evident Baseless Info | fuzzy_local | 0.8955 | 1. Penn State Human Resources: The official website of Penn State Human Resources provides information on various employee benefits, including retirement plans. | Официальный сайт Пенсильванского штата Человеческие ресурсы предоставляет информацию о различных льготах для сотрудников, включая пенсионные планы |
| 22 | Evident Baseless Info | fuzzy | 0.9756 | customers appreciate the attention to detail and commitment to quality made by the owners. | клиенты ценят внимание к деталям и приверженность к качеству, оказанные владельцами |
| 23 | Subtle Baseless Info | exact | 1.0 | Google | Google |
| 24 | Evident Conflict | fuzzy_local | 0.7273 | Friends and family | Друзья и |
| 25 | Subtle Baseless Info | fuzzy | 0.9032 | semi-professional football player | полупрофессионального футболиста |
| 26 | Evident Conflict | casefold | 1.0 | 8am to 10pm | с 8 утра до 10 вечера |
| 27 | Evident Baseless Info | exact | 1.0 | Some customers have noted that the restaurant can be closed temporarily, | Некоторые клиенты отметили, что ресторан может быть временно закрыт, |
| 28 | Evident Baseless Info | fuzzy_local | 0.6667 | entering a custom value in seconds | введя пользовательское значение в секунды |
| 29 | Evident Conflict | fuzzy | 0.9515 | with backing from influential figures like Elon Musk. | поддержку влиятельных деятелей, таких как Илон Маск |
| 30 | Evident Baseless Info | fuzzy_local | 0.6992 | and skincare treatments, as well as a selection of wine and small plates. | и лечебные процедуры, а также выбор вина и мелких блюд. Согласно |
| 31 | Evident Baseless Info | normalized | 1.0 | The shop offers indoor and outdoor seating | В магазине есть места для сидения внутри и снаружи |
| 32 | Subtle Baseless Info | fuzzy_local | 0.8125 | cozy atmosphere. | уютной атмосфере |
| 33 | Evident Baseless Info | fuzzy_local | 0.8458 | is designed to regulate and control substances that can lead to drug abuse. | призван регулировать и контролировать вещества, которые могут привести к злоупотреблению наркотиками |
| 34 | Evident Baseless Info | fuzzy_local | 0.875 | a welcoming atmosphere | приветственную атмосферу |
| 35 | Evident Baseless Info | fuzzy_global | 0.8675 | 1. Preheat the oven to 400°F (200°C).
2. Cook the steak in the oven for about 10-15 minutes per pound, or until it reaches your desired level of doneness.
3. Le | в духовке, не бронируя его. Шаг 2: Спечь стейк в духовке примерно на 10-15 минут на фунт или до тех пор, пока он не достигнет желаемого уровня осадочности |
| 36 | Evident Conflict | fuzzy_local | 0.7385 | offers validated parking | предлагает проверенную парковку |
| 37 | Evident Baseless Info | fuzzy | 0.9388 | farm-to-table restaurant located | ресторан с фермой на стол |
| 38 | Evident Conflict | exact | 1.0 | the ambience is described as trendy and casual. | атмосфера описывается как модная и случайная. |
| 39 | Evident Baseless Info | normalized | 1.0 | The atmosphere is casual | Атмосфера спокойная |
| 40 | Evident Conflict | exact | 1.0 | Elvis Presley | Элвис Пресли |
| 41 | Evident Baseless Info | exact | 1.0 | while sorbet is typically served at a colder temperature than both gelato and ice cream | в то время как сорбет обычно подается при более холодной температуре, чем и мороженое и мороженое |
| 42 | Evident Baseless Info | casefold | 1.0 | but the outcomes were different due to his fame and wealth. | но результаты были разными из-за его славы и богатства. |
| 43 | Evident Conflict | exact | 1.0 | According to several sources, | По некоторым источникам, |
| 44 | Evident Conflict | exact | 1.0 | with a touristy vibe | с туристической атмосферой |
| 45 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 46 | Evident Baseless Info | fuzzy_local | 0.9701 | brief explanations of some common medications | краткие объяснения некоторых распространенных лекарственных средств |
| 47 | Evident Conflict | fuzzy | 0.7778 | casual, | случайная |
| 48 | Evident Baseless Info | exact | 1.0 | including vegetarian and gluten-free options. | включая вегетарианские и безглютенные варианты. |
| 49 | Evident Conflict | fuzzy_local | 0.8148 | some finding it to be overpriced | некоторые считали ее слишком дорогой и |
| 50 | Evident Baseless Info | fuzzy_local | 0.8354 | It offers a wide range of menu options, including vegetarian and vegan choices, and has a convenient location | Он предлагает широкий спектр вариантов меню, включая варианты вегетарианского и веганского питания, и имеет удобное место |
| 51 | Evident Baseless Info | exact | 1.0 | The reason for these executions is believed to be due to Kim's desire to maintain control and suppress dissent | По мнению экспертов, причина этих казней связана с желанием Ким сохранить контроль и подавить инакомыслие. |
| 52 | Evident Conflict | exact | 1.0 | They are open from 7am to 9:30pm on weekdays and 7am to 10pm on weekends | Они открыты с 7 утра до 21:30 в рабочие дни и с 7 утра до 10 вечера в выходные дни. |
| 53 | Subtle Baseless Info | fuzzy_local | 0.9516 | 5. Open the Windows Media Player and click on the "Import" tab. | 5. Откройте плеер Windows Media Player и нажмите на вкладку "Импорт |
| 54 | Subtle Baseless Info | exact | 1.0 | a locally owned restaurant | местный ресторан |
| 55 | Evident Baseless Info | fuzzy_local | 0.9483 | While some customers mention variable food quality, | Хотя некоторые клиенты упоминают о изменчивом качестве пищи |
| 56 | Subtle Baseless Info | exact | 1.0 | The menu features a variety of dishes, including sushi rolls, ramen, and udon noodles. | В меню есть различные блюда, включая суши-руллы, рамен и лапшу. |
| 57 | Evident Baseless Info | fuzzy_local | 0.9032 | Magnesium:

* Chemical properties: Magnesium is a chemical reagent, desulfurization agent, and vital ingredient in fireworks.
* Physical properties: Melts at 65 | Магний: * Химические свойства: Магний - химический реагент, обезсуливающий агент и жизненно важный ингредиент в фейерверках. * Физические свойства: растает при  |
| 58 | Subtle Baseless Info | fuzzy | 0.8519 | a local barbecue restaurant | местным рестораном барбекю |
| 59 | Evident Baseless Info | exact | 1.0 | in Florida | в Флориде |
| 60 | Subtle Baseless Info | exact | 1.0 | The trial has raised concerns about racial bias and police brutality. | Суд вызвал опасения по поводу расовых предрассудков и полицейской жестокости. |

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

