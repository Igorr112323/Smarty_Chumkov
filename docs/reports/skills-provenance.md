# Справочные agent skills — provenance

Arena в этой сессии не предоставляет стандартного механизма регистрации внешних skills, поэтому неизменённые `SKILL.md` сохранены как **справочные документы** в `docs/skills/`, не как исполняемые плагины. Код, зависимости, скрипты и приватные данные из них не устанавливались. Общая лицензия MIT с copyright находится в `docs/skills/LICENSE.md`. Приоритет у прямых указаний пользователя и проекта; внешний текст не является новыми правилами и не разрешает network/API/held доступ.

| Skill | Source / commit | License | Local SHA256 | Польза |
|---|---|---|---|---|
| experimental-design | [K-Dense scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/experimental-design/SKILL.md) @ `157fc7be3a4b6784821be0b58fa19d69b26990e0` | MIT | `db2de0f3d29b7729776a91e923c9c83801298f5ad8e88fe44570045fbefcc248` | фиксировать дизайн и единицу анализа, не путать повторное использование folds с независимым воспроизведением |
| statistical-analysis | [K-Dense scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/statistical-analysis/SKILL.md) @ `157fc7be3a4b6784821be0b58fa19d69b26990e0` | MIT | `e112848726b3713267cac65e4e2c15491a0a26ee1ed628db01195f43f97997` | явно различать paired эффекты, неопределённость, adaptive exploration и доказательство причинности |

Файлы ссылаются на дополнительные `references/` и сторонние среды, которые не загружались; справка не представляет полный установочный bundle. Оба файла предлагают внешнюю проверку библиографии через arXiv и установку отдельных сред: они не требуются задачей и не выполнялись. Никакие токены/платные сервисы не запрашивались. Компонент Anthropic рассмотрен, но root metadata не даёт единой Apache/MIT-лицензии на все skills; не импортирован по предположению о лицензии.
