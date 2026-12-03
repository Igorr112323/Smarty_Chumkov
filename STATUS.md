# Проект 117812 — статус приёмки

Подтверждённого сводного CI-снимка текущих изменений пока нет. **Ни одна метрика не объявляется закрытой.**

- [Текущие PR](https://github.com/Igorr112323/Smarty_Chumkov/pulls)
- [Actions и видимые артефакты](https://github.com/Igorr112323/Smarty_Chumkov/actions)
- [Задачи](https://github.com/Igorr112323/Smarty_Chumkov/issues)
- [Протокол](docs/protocol.md) · [Data registry](docs/data_registry.md) · [CI](docs/github_delivery.md)

`dashboard.yml` генерирует `STATUS.md`, `status.json` и `index.html` только из Actions-артефактов одного source SHA. Downloadable artifact: **ci-dashboard**. Нет run identity — нет измерения. Val не является held acceptance. Неполная проверка не считается сдачей.

Этот начальный файл заменяет прежнюю вручную поддерживаемую таблицу неподтверждённых чисел. Следующий численный snapshot должен генерироваться `tools/build_dashboard.py` из скачанных CI evidence, а не редактироваться вручную.
