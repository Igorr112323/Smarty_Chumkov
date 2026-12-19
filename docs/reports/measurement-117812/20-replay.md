# Проверка результатов исследования 20

Локальная копия состоит из папок `model`, `replay` и `data`. В Git хранятся исходники, правила и счётчики. Веса и документы не публикуются. Для локальных команд используется Python 3.12, CPU и установленные зависимости проекта, в том числе NumPy, SciPy, scikit-learn, PyTorch, transformers, tokenizers и ONNX Runtime. На Windows сначала загружается ONNX Runtime. Не запускайте Python с флагом `-O`, проверки используют assert.

## Пересчёт

Из папки `replay` выполняются следующие команды без сети и без повторного обучения.

```powershell
python -m tools.prec_inspect
python -m tools.prec_summary
python -m tools.prec_uncertainty
```

Первая проверяет распакованный JSONL, длины, непересечение, срезы, хеши, счётчики и уникальность новых ответов. Вторая проверяет хеш зафиксированных настроек, заново сопоставляет координаты с train и пересчитывает все 15 целых счётчиков для каждого фолда. Результат сохраняется в `out/20-*.csv` и `out/20-transitions.json`. Третья команда делает парный бутстрэп на 533 группах документов с фиксированным seed. Выборки `out/data/train.jsonl` и `out/data/val.jsonl` предназначены для локальной проверки. В локальном пакете нет текстов held.

Для повторного получения прогнозов нужна отдельная копия `replay`. При копировании исключите только шесть файлов `out/prec*-final.json` и соответствующие `out/prec*-coords.json`. Исходные `mass-final-2.json` и `mass-coords-2.json` нужны для сравнения. Команды отказываются перезаписывать уже сохранённые итоговые замеры.

```powershell
python -m tools.prec_study --final
python -m tools.prec_second --final
python -m tools.prec_third --final
python -m tools.prec_fourth --final
python -m tools.prec_fifth --final
python -m tools.prec_sixth --final
python -m tools.prec_summary
```

## Обучение

В отдельной рабочей копии с кэшами исследования 19 повторить расчёт всех дополнительных моделей можно в порядке ниже. Запускать из корня копии. Сначала в старом исследовании должны быть получены `out/dec-K-P.json`, `mass-signals-K-P.gz`, `decision-cache.jsonl`, `decision-trace.json`, исходный результат стадии 2 и 15 внутренних прогнозов `cause-K-J.json`. Они уже включены в локальную папку. Копируйте её как обычные файлы перед переобучением, так как большие неизменяемые файлы связаны с рабочей папкой жёсткими ссылками.

```powershell
python -m tools.prec_matrix
python -m tools.prec_anah
python -m tools.prec_fit
python -m tools.prec_study
python -m tools.prec_ruf
python -m tools.prec_meta_fit
python -m tools.prec_second
python -m tools.prec_third
python -m tools.prec_fourth
python -m tools.prec_fifth
python -m tools.prec_long
python -m tools.prec_sixth
```

Модули `prec_anah` и `prec_ruf` конвертируют оригинальные загрузки перед построением матриц. Если исходные тексты не загружены, сохранённые матрицы полностью заменяют конвертацию. Для автономного повторного обучения на них пропустите `prec_matrix`, `prec_anah`, замените запуск `prec_ruf` на `python -c "from tools.prec_ruf import register,train; register(); train()" --only ruf augmented` и `prec_long` на `python -c "from tools.prec_long import register,train; register(); train()" --only long both combined`. Для получения предсказаний и итоговых счётчиков затем выполните шесть зафиксированных команд с `--final`. Протокол сохраняет каждую серию до измерений, автоматического повышения статуса по внешней оценке нет.

### Сбор из исходников

Первоначальная конвертация использует `tools.prec_raw --download` (14 файлов с SHA-256), `tools.prec_fetch` и `tools.prec_tydi` (закреплённые ревизии, DuckDB 1.2.2 и curl.exe). Для MTS используется проверенный `out/mass-source.jsonl` исследования 19. Его можно пересоздать модулем `tools.mass_source` по ссылке SOURCE и контрольной сумме EXPECTED из этого модуля с файлом `out/mtseq.csv`. Исключения прежней разметки находятся в `tools/prec_exclusions.json`. Затем выполняются `tools.prec_inputs` и `tools.prec_own` до команд обучения. Повторный расчёт зафиксированных нейронных признаков выполняют `tools.prec_evidence` и `tools.prec_latent` с локальным `out/nli20` до `tools.prec_meta_fit`. Для серии E нужны оценки D. Скачивание требуется лишь при пересоздании исходных входов и не входит в работу предиктора.

### Прикладная копия

Полные модели переобучены на train командами ниже. У отдельных методов медианы пяти порогов, у C также медианы пяти оценок положения. Это правила выпуска локальной копии. Качество измерено отдельно по фолдам.

```powershell
python -m tools.prec_fit --release original rag rbr tydi own all anah complete
python -m tools.prec_ruf --release ruf augmented
python -m tools.prec_long --release long both combined
python -m tools.prec_meta_fit --release
python -m tools.prec_fourth --release
```

Ключевые файлы решений находятся в `tools/prec*lock.json`, полные головы в `tools/prec-*.json`. В локальной сборке для C также скопирован `out/prec-joint-models.json` в `tools/`. Ограничения исследовательской копии составляют 5 000 символов ответа и 50 000 документа. Быстрый режим измеряется отдельно.

Пять обучающих подмножеств A содержат по 330–331 базовой паре, к ним добавляются только разрешённые протоколом вспомогательные данные. Модели второй ступени в B используют внутренние прогнозы на A. В C параметры распределения вероятности по положениям и варианту «без ошибки» обучаются на C каждого фолда. В D представления замороженной [RuBERT bilingual NLI](https://huggingface.co/cointegrated/rubert-tiny-bilingual-nli/tree/3907306f5e5d65e281a524c536883b766c89ded2) отбираются по текстам. Метки для их классификаторов берутся только из A. Разрешение на публичное распространение весов этой модели не подтверждено, в Git они не добавлены. E использует версии оценок D. Для F заранее фиксировались и прямые сравнения без повторного выбора порога, и отдельные адаптивные варианты.

[Источники и условия](20-sources.md) · [Измерения](20-results.md) · [По фолдам](20-folds.csv)
