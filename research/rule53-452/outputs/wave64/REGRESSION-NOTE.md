# R64.8 на Windows. Четыре ошибки при запуске CLI

**Результат XGP-196 за 31 декабря 2026 г. — 66 из 70 тестов прошли, 4 завершились ошибкой защиты.** Для этих четырёх проверок нет результата работы дочерней CLI. Отдельные 10 из 10 статических проверок страницы в число 70 не входят.

## Доказательства

Сверены summary.json (локальный архив), pytest.json (локальный архив), stdout.txt (локальный архив) и exit.json (локальный архив) единственной сохранённой попытки. CPython 3.12.14 под Windows, pytest 9.2.0. Собраны 70 уникальных узлов. Этапы setup и teardown успешны во всех 70 случаях. На этапе call зарегистрированы 66 passed и 4 failed. Ниже номера строк взяты из сохранённых трассировок.

| Узел в tests/test_cli.py | Строка вызова | Строки stdout.txt |
| --- | ---: | ---: |
| test_verify_cli_prints_json | 14 | 4–23 |
| test_verify_cli_reads_files | 27 | 25–45 |
| test_model_backend_without_weights_prints_message | 34 | 47–67 |
| test_model_backend_without_head_prints_message | 45 | 69–88 |

**Общая причина.** Все четыре стека проходят через run_cli, строка 10. Вызов subprocess.run передаёт sys.executable первым элементом списка аргументов, без отдельного параметра executable. В кадре subprocess.py, строка 1534, событие subprocess.Popen передаёт executable отдельным первым аргументом. unit_data_guard.py (локальный архив), строки 80–81, направляет его в _check_python_child. Там в строке 44 вызов `os.fsdecode(executable)` получает None. Трассировки идентичны с этого кадра и завершаются `TypeError: expected str, bytes or os.PathLike object, not NoneType`. Проверка наследования PYTHONPATH в строках 48–51, разбор argv в строках 52–67 и запуск CLI не достигнуты.

[worker2.py](../../work/w64/regression/worker2.py#L13), строки 13–22 и 64–65, проверяет активацию исходной защиты и порядок путей isolation, tree, vendor. В pytest.json зафиксированы `guard_active=true`, `allowed_python_children=0`, пустые collection_errors и additional_audit_signals. Счётчик дочерних процессов относится ко второму обработчику worker2.py, строки 34–39 и 51. Ошибка первого обработчика произошла раньше. Журнал не содержит отказа за доступ к файлу или неправильный PYTHONPATH. Отсутствие дополнительных сигналов само по себе не доказывает полноту изоляции.

[execution8.py](../../work/w64/regression48/execution8.py#L48), строки 48–55, маркирует такую ошибку как guard_error по присутствию unit_data_guard.py в сообщении. Код выхода pytest и worker равен 1. По строкам 63–68 новый запуск контроллера при таком результате возвращает 2. Успешная сверка сохранённого отчёта в режиме --verify подтверждает его согласованность и не меняет результат тестов.

## Контрольные суммы и границы вывода

| Файл | SHA-256 |
| --- | --- |
| confirmation/summary.json | `6affd50ce632aa924721cc22ddc4cb9df5135f91050f53761df7d6fc0547e8b1` |
| confirmation/pytest.json | `ae050dbf53f171f2d71684de720959a53ae0273c43b6197cd68d0af29412004e` |
| confirmation/stdout.txt | `3d02de6ae0b14d466fabd5a4072d979d61502274e07ca22c989907370a125c03` |
| unit_data_guard.py, исходный и копия | `228a33f9488ca44f6e6eea50dfa364eeb9a0c73a604afa5b315455cb21e39c93` |
| worker2.py и confirmation/worker.py | `207fffc8a6b9148fcd0afa6a1bb4177f45b66db29aae77e01e4d4b4fdf1ae036` |

Хеши pytest.json, stdout.txt, exit.json и worker.py совпали с записями в summary.json. Защита и исполнитель совпали с исходными файлами побайтно по SHA-256. Причина установлена для этой попытки по журналам. Поведение CLI при обработке этих четырёх сценариев и дальнейшие проверки argv остаются неподтверждёнными. Другие проверки CLI нельзя прибавлять к результату R64.8. В рамках разбора запусков и изменений запечатанного комплекта не было.
