# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-29T16:01:23Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 7664 |
| переведено и записано пар | 7664 |
| отброшено пар | 0 |
| спанов всего | 14289 |
| спанов перенесено (verified) | 12103 |
| спанов unverified | 2186 |
| из перенесённых — низкая уверенность (fuzzy < 0.75) | 1244 |
| доля перенесённых | 84.70% |
| методы сопоставления | {"exact": 3744, "fuzzy_local": 5744, "casefold": 465, "normalized": 513, "fuzzy": 1522, "fuzzy_global": 107, "nearest": 8} |
| нечёткие совпадения, медиана score | 0.8696 |
| отношение длин документ ru/en, медиана | 1.007 |
| отношение длин ответ ru/en, медиана | 1.0 |
| ответов с долей кириллицы < 0.6 | 2 |
| ответов с долей кириллицы < 0.85 | 38 |
| движки | [{"shard": 0, "engine": "hf-nllb", "chars": 65284, "items": 58, "seconds": 1216.0, "chars_per_second": 53.7, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 3.1}]}, {"shard": 1, "engine": "hf-nllb", "chars": 46965, "items": 53, "seconds": 596.3, "chars_per_second": 78.8, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.6}]}, {"shard": 2, "engine": "hf-nllb", "chars": 80934, "items": 59, "seconds": 1011.1, "chars_per_second": 80.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.5}]}, {"shard": 3, "engine": "hf-nllb", "chars": 72737, "items": 68, "seconds": 1147.9, "chars_per_second": 63.4, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 3.0}]}, {"shard": 4, "engine": "hf-nllb", "chars": 53040, "items": 57, "seconds": 919.8, "chars_per_second": 57.7, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.8}]}, {"shard": 5, "engine": "hf-nllb", "chars": 77015, "items": 67, "seconds": 1316.3, "chars_per_second": 58.5, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.7}]}] |

## Почему пары отброшены

- отброшенных пар нет

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- Evident Conflict: 977
- Evident Baseless Info: 889
- Subtle Baseless Info: 288
- Subtle Conflict: 32

## Примеры для ручной проверки (60 из 12103)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|
| 1 | Evident Conflict | exact | 1.0 | Customers can park their cars on the street or in a lot nearby. | Клиенты могут парковать свои машины на улице или на близлежащем парке. |
| 2 | Evident Conflict | fuzzy | 0.8421 | ambiance | атмосферой |
| 3 | Subtle Baseless Info | exact | 1.0 | 80 km northwest of the capital city of Kathmandu | 80 км к северо-западу от столицы Катманду |
| 4 | Evident Baseless Info | exact | 1.0 | has been open for several years | открыт уже несколько лет. |
| 5 | Subtle Baseless Info | casefold | 1.0 | many customers have praised the outdoor seating area | многие клиенты высоко оценили зону для открытых сидений |
| 6 | Evident Baseless Info | fuzzy_local | 0.6984 | with a casual and intimate atmosphere | спокойная и интимная атмосфера |
| 7 | Subtle Baseless Info | fuzzy_local | 0.9008 | this restaurant is a top choice for locals and visitors alike | этот ресторан является лучшим выбором для местных жителей и посетителей |
| 8 | Evident Baseless Info | exact | 1.0 | the restaurant accepts takeout orders | ресторан принимает заказы на takeout |
| 9 | Evident Conflict | normalized | 1.0 | Wi-Fi, | Wi-Fi |
| 10 | Evident Conflict | exact | 1.0 | there are validated street parking spots nearby | вблизи есть проверенные уличные парковочные места |
| 11 | Evident Baseless Info | fuzzy_local | 0.9524 | such as those found in nuts, seeds, and avocados, as they help the body process vitamins and minerals essential for hair growth. (Passage 2) | такие как те, которые содержатся в орехах, семенах и авокадо, поскольку они помогают организму перерабатывать витамины и минералы, необходимые для роста волос |
| 12 | Evident Conflict | fuzzy_local | 0.8539 | Monday to Friday (10:00 AM - 10:00 PM) | с понедельника по пятницу (10:00 AM - 10:00 |
| 13 | Evident Conflict | fuzzy | 0.7879 | street parking | уличной парковкой |
| 14 | Evident Conflict | exact | 1.0 | 11 am to 8 pm | 11 утра до 8 вечера |
| 15 | Evident Conflict | fuzzy_local | 0.7143 | Monday through Saturday from 0:00 AM to 0:00 PM, and Sunday from 0:00 AM to 0:00 PM. | с понедельника по субботу с 0:00 до 0:00 вечера и с 0:00 до 0:00 вечера в воскресенье. Хотя WiFi нет, в |
| 16 | Evident Baseless Info | normalized | 1.0 | The restaurant has a convenient location in a business park | Ресторан располагается в удобном месте в бизнес-парке |
| 17 | Evident Conflict | fuzzy | 0.88 | "logical next step" | логическим следующим шагом |
| 18 | Evident Conflict | exact | 1.0 | To complete level 131, you need to rescue 4 pets and score 15,000 points. (Passage 1) | Чтобы завершить уровень 131, нужно спасти 4 домашних животных и набрать 15 000 очков. |
| 19 | Evident Baseless Info | exact | 1.0 | However, other reviewers have had positive experiences, mentioning good food, attentive service, and a romantic atmosphere. | Однако другие рецензенты имели положительные ощущения, упомянув о хорошей еде, внимательном служении и романтической атмосфере. |
| 20 | Evident Conflict | fuzzy_local | 0.8511 | romantic atmosphere | романтической атмосферой |
| 21 | Evident Conflict | casefold | 1.0 | but it does not mention anything about the severity of the condition | но в нем ничего не говорится о серьезности заболевания. |
| 22 | Evident Baseless Info | fuzzy_local | 0.9722 | and the tail should be long and slender. | а хвост должен быть длинным и тонким |
| 23 | Evident Conflict | exact | 1.0 | 10pm | 10 вечера |
| 24 | Evident Baseless Info | fuzzy_local | 0.8325 | convenient location near the city's industrial area, making it a popular spot for lunchtime diners | удобным расположением вблизи промышленной зоны города, что делает его популярным местом для обеда |
| 25 | Evident Baseless Info | fuzzy_local | 0.7642 | Despite being in the final stages of cancer | Несмотря на то, что раковый приступ был на последних стадиях, Раптон |
| 26 | Evident Baseless Info | fuzzy_global | 0.8627 | 2. Find the folder containing the photo you want to copy and right-click on it.
3. Select Copy or press Ctrl+C to copy the folder to the clipboard. | Выберите Копировать или нажмите на кнопку Ctrl+C, чтобы скопировать папку на клипборд |
| 27 | Subtle Baseless Info | exact | 1.0 | for rebuilding homes, providing medical care, and addressing other needs. | для восстановления домов, оказания медицинской помощи и удовлетворения других потребностей. |
| 28 | Subtle Baseless Info | exact | 1.0 | a process known as iodization | процесс, известный как йодизация |
| 29 | Subtle Baseless Info | normalized | 1.0 | The reviewers mention that the atmosphere is relaxed and romantic, | Рецензенты отмечают, что атмосфера спокойная и романтичная |
| 30 | Evident Baseless Info | exact | 1.0 | but does not offer Wi-Fi | но не предлагает Wi-Fi |
| 31 | Subtle Baseless Info | fuzzy_local | 0.8929 | a popular local restaurant | популярным местным рестораном |
| 32 | Evident Baseless Info | fuzzy_local | 0.7632 | Tucker, who is dealing with his own problems. | Текер, который занимается своими проблемами |
| 33 | Evident Baseless Info | fuzzy_local | 0.8354 | It offers a wide range of menu options, including vegetarian and vegan choices, and has a convenient location | Он предлагает широкий спектр вариантов меню, включая варианты вегетарианского и веганского питания, и имеет удобное место |
| 34 | Subtle Conflict | fuzzy_local | 0.9136 | helpful nature of the owners, Betty and Paul | полезный характер владельцев, Бетти и Пола |
| 35 | Subtle Baseless Info | fuzzy | 0.8687 | Reservations are accepted for parties of six or more | Заказ принимается для сторон в шесть и более |
| 36 | Evident Baseless Info | fuzzy_local | 1.0 | 6. Proofread your cover letter carefully to ensure it is error-free and polished. | 6. Прочитайте сопроводительное письмо внимательно, чтобы убедиться, что оно чистое и без ошибок |
| 37 | Subtle Baseless Info | normalized | 1.0 | (27°C) | 27°C |
| 38 | Subtle Baseless Info | exact | 1.0 | Google | Google |
| 39 | Evident Baseless Info | fuzzy_local | 0.8593 | Some customers have praised the restaurant for its ambiance, music, and WiFi. | Некоторые клиенты высоко оценили ресторан за его атмосферу, музыку и WiFi |
| 40 | Evident Conflict | fuzzy_local | 0.8598 | except Sunday when it closes at 8 pm. | кроме воскресенья, когда он закрывается в 8 вечера |
| 41 | Evident Conflict | casefold | 1.0 | 5:30am to 9:00pm Monday through Sunday | с 5:30 до 21:00 с понедельника по воскресенье |
| 42 | Subtle Baseless Info | fuzzy | 0.9565 | live and entertaining | живой и развлекательной |
| 43 | Evident Baseless Info | fuzzy_local | 0.8722 | Some customers have noted that the portions can be a bit small | Некоторые покупатели отметили, что порции могут быть немного малыми |
| 44 | Evident Baseless Info | fuzzy_local | 0.8447 | The United Nations has launched an appeal for $1.6 billion in aid | Организация Объединенных Наций обратилась за 1 доллара. 6 миллиардов долларов |
| 45 | Subtle Baseless Info | exact | 1.0 | pastries | печенье |
| 46 | Evident Baseless Info | fuzzy_local | 0.931 | has been in prison for the past seven years | в тюрьме последние семь лет |
| 47 | Evident Conflict | fuzzy_local | 0.9688 | attended her cousin's trial | присутствовали на суде ее кузена |
| 48 | Evident Baseless Info | fuzzy_local | 0.8852 | a fast-paced weight loss program | быстрорастущая программа по |
| 49 | Subtle Baseless Info | fuzzy | 0.9143 | authentic and deliciously | подлинный и вкусно |
| 50 | Subtle Conflict | exact | 1.0 | stone | камень |
| 51 | Evident Baseless Info | fuzzy_local | 0.7714 | 4. Eligibility: Both IRAs and Roth IRAs have eligibility requirements, but Roth IRAs have stricter eligibility rules than Traditional IRAs. For example, Roth IR | IRA, так и Roth IRA имеют требования к подходу, но Roth IRA имеют более строгие правила подхода к участию в конкурсе, чем традиционные IRA |
| 52 | Evident Baseless Info | fuzzy_local | 0.8495 | the chances of success decrease as time passes and more data is written to the drive. Therefore, it's essential to act quickly and use specialized software to m | мере того, как время проходит и больше данных записывается на диск. Поэтому важно действовать быстро и использовать специализированное программное обеспечение д |
| 53 | Evident Conflict | exact | 1.0 | On November 1, 2020, | 1 ноября 2020 года |
| 54 | Evident Baseless Info | exact | 1.0 | However, it's important to note that smoothies alone may not lead to significant weight loss, and a balanced diet and regular physical activity are also essenti | Однако важно отметить, что сам смузи не может привести к значительной потере веса, а сбалансированная диета и регулярная физическая активность также необходимы  |
| 55 | Evident Baseless Info | exact | 1.0 | The menu includes a variety of Korean dishes such as bibimbap, bulgogi, and kimchi stew, as well as other Asian-inspired dishes. | В меню входят различные корейские блюда, такие как бибимбап, булогоги и кимчи, а также другие блюда, вдохновленные азиатскими традициями. |
| 56 | Subtle Conflict | fuzzy_local | 0.7397 | offers high-quality food | предлагается высококачественная питьевая и |
| 57 | Evident Conflict | normalized | 1.0 | Wednesday through Sunday operating from 4:00 PM to 1:30 AM. | с среды по воскресенье работают с 16:00 до 01:30 |
| 58 | Evident Conflict | exact | 1.0 | 2-3 hours | 2-3 часа |
| 59 | Evident Conflict | exact | 1.0 | They offer both indoor and outdoor seating | Они предлагают как внутренние, так и наружные сидения |
| 60 | Evident Baseless Info | fuzzy_local | 0.8679 | dry season (June to December) | сухой сезон (июнь - декабрь |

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


## Итог: полный набор, независимый аудит

Полный прогон по всем 7 664 ответам с разметкой выполнен на GitHub Actions (движок `hf-nllb`,
NLLB-200-distilled-600M, EN→RU): 80 шардов по ~130 тыс. знаков + два добивочных прогона. Ниже —
числа из `audit.json`, посчитанные отдельным скриптом `tools/check_ragtruth_ru.py`, а не тем же кодом,
который делал перенос (проверка «своими глазами» второго инструмента).

| показатель | значение |
|---|---|
| пар (ответ + документ) | 7 664 из 7 664 |
| документов | 2 696 |
| спанов | 14 289 |
| спанов перенесено (verified) | 12 103 (**84,70 %**) |
| из них низкая уверенность (fuzzy 0,65–0,75) | 1 244 |
| unverified | 2 186 |
| координаты: text == slice(response) | 12 103 / 12 103, ошибок 0 |
| выход за границы ответа / пустой текст / неизвестный тип | 0 / 0 / 0 |
| дубликаты `pair_id` | 0 |
| отношение длин документа ru/en | медиана 1,007 (0,777–2,815) |
| отношение длин ответа ru/en | медиана 1,000 (0,591–2,479) |
| доля кириллицы в ответах | медиана 0,979 (мин. 0,557) |
| доля латиницы (имена, цитаты, бренды) | медиана 0,020 |
| сохранность чисел (канонические цифры) | медиана 0,900; 979 ответов (15 %) теряют больше половины цифр |

Пересечения документов с нашими корпусами (gold_v3, mFAVA, v19, RusHallu-стиль v26) нет — ни одна пара
не отброшена по overlap.

### Что честно сказать про качество

- **84,7 % спанов перенесено, 15,3 % — нет.** Это не «натянуто»: unverified ставится, когда якорь
  (предложение спана) не нашёлся в русском ответе ни точно, ни нормализованно, ни нечётко (0,65),
  ни по ожидаемой позиции. Потеря идёт от перефраза NLLB: хвостовые формулировки вроде
  «…regarding the date of her passing» превращаются в «…что она умерла до 7 февраля 2022 года»,
  и исходная подстрока исчезает. Короткие точные вставки переносятся почти всегда.
- **1 244 перенесённых спана — низкая уверенность** (0,65–0,75): в данных у них `relaxed: true`,
  в таблице примеров их видно. Для обучения их лучше фильтровать по `score >= 0,75`.
- **Unverified распределены ровно по типам** (~20 % в каждом): это свойство перевода, а не разметки.
  Evident Conflict 977, Evident Baseless Info 889, Subtle Baseless Info 288, Subtle Conflict 32.
- **Числа.** Медиана 0,90; часть «потерь» — русские нормы («20th century» → «XX века»,
  «26,000» → «26 000», «тысячи» словами), часть — реальные потери при перефразе
  («summary within 42 words» → «Вот краткое содержание»).
- **38 ответов с долей кириллицы < 0,85** — это ответы, где английский остаётся в цитатах, названиях
  и терминах («do not turn off target tizen», Rolling Stone, UVA). Это не непереведённые куски,
  а сохранённые цитаты; английских фрагментов текста, которых не было в оригинале, нет.
- **5 спанов покрывают весь ответ** — это ожидаемо: в RAGTruth есть ответы, галлюцинация в которых
  составляет ответ целиком.
- `label_type` и `meta` скопированы из английского набора без перевода.

### Что было починено по дороге (иначе числа были бы хуже)

1. Документы сначала резались на куски по 700 знаков — NLLB терял содержимое (отношение длин 0,71),
   а «склейка до 700 знаков» схлопывала документ в один кусок и обрезала его по 508 токенам
   (отношение длин падало до 0,247). Теперь и документы, и ответы переводятся **по предложениям**,
   отношение длин документа 1,007.
2. 2 022 из 2 965 документов в RAGTruth — словари (Data2txt: name/address/city/attributes).
   Они сериализуются в JSON-текст перед переводом (`source_text`), иначе конвейер падал.
3. Батч на 180 последовательностей валил раннер по памяти — введены подбатчи (24 последовательности /
   5 000 знаков) и динамический `max_length`.
4. Промежуточные результаты больше не теряются: `translations.jsonl.gz` собирается из шардов и
   дополняется, `progress.json` не даёт переводить одно и то же дважды.

### Воспроизведение

```bash
gh workflow run translate_ragtruth.yml -f scope=spans -f shards=80 -f max_minutes=42 -f finalize=true
python tools/check_ragtruth_ru.py     # независимый аудит собранного набора
```
