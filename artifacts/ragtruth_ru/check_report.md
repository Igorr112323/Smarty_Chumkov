# RAGTruth_en → ru: проверка перевода и переноса разметки

Сгенерировано: 2026-11-29T15:04:59Z

## Числа

| показатель | значение |
|---|---|
| пар в области перевода | 7664 |
| переведено и записано пар | 0 |
| отброшено пар | 7664 |
| спанов всего | 0 |
| спанов перенесено (verified) | 0 |
| спанов unverified | 0 |
| из перенесённых — низкая уверенность (fuzzy < 0.75) | 0 |
| доля перенесённых | 0.00% |
| методы сопоставления | {} |
| нечёткие совпадения, медиана score | None |
| отношение длин документ ru/en, медиана | None |
| отношение длин ответ ru/en, медиана | None |
| ответов с долей кириллицы < 0.6 | 0 |
| ответов с долей кириллицы < 0.85 | 0 |
| движки | [{"shard": 0, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.5}]}, {"shard": 1, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.9}]}, {"shard": 2, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 3.0}]}, {"shard": 3, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.4}]}, {"shard": 4, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.7}]}, {"shard": 5, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.6}]}, {"shard": 6, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.7}]}, {"shard": 7, "engine": "hf-nllb", "chars": 0, "items": 0, "seconds": 0.0, "chars_per_second": 0.0, "engine_attempts": [{"engine": "ct2-nllb", "error": "ImportError: libctranslate2-032e8c30.so.4.3.1: cannot enable executable stack as shared object requires: Invalid argument", "seconds": 0.0}, {"engine": "hf-nllb", "error": null, "seconds": 2.5}]}] |

## Почему пары отброшены

- ответ не переведён: 7664

## Пересечение документов с нашими корпусами

- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются с RusHallu-RAG, mFAVA и синтетикой v19/v26

## Unverified по типам разметки

- unverified спанов нет

## Примеры для ручной проверки (0 из 0)

| # | тип | метод | score | английский спан | русский спан |
|---|---|---|---|---|---|

