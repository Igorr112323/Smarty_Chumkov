# Encoder/head binding — fail closed

Задачи #24/#32/#37. Проверка совместимости артефактов — **не** подтверждение качества, происхождения всех весов или выполнения M9/M17/M19. Принятой contract head в репозитории пока нет; старый путь `run_model_eval.py` не является разрешённым clean trainer.

## Идентичность encoder

`encoder-bundle-v1` — SHA-256 canonical JSON со schema и отображением относительных имён файлов в SHA-256 содержимого. Для self-contained local checkpoint его config/vocabulary уже входят в `.pt`; для HF bundle учитываются config, все weight files, поддерживаемые vocabulary/tokenizer inputs и shard indexes. Перемещение каталога не меняет ID; изменение weights **или токенизатора** меняет. Symlink bundles/files отклоняются. Raw SHA одного `.pt` и ID всего encoder bundle — разные величины, они не подменяются друг другом.

HF metadata содержит фактический `model.config.model_type`, например архитектурное семейство, а не прежнюю константу `ai-forever/ruSciBERT` для любого каталога. Это не доказательство бренда/источника pretrained weights; происхождение должно подтверждаться отдельно. Сеть для load не требуется и не разрешается (`local_files_only=True`). Local checkpoint загружается ограниченным `weights_only=True`; это не обещание OS sandbox или приёмка безопасности всего legacy/HF стека.

## Head schema

`spanver-model-head-v1` требует:

- точные `encoder_id_version`, encoder bundle SHA и `feature_schema_version`;
- точный список и порядок активных признаков, без усечения по `zip`;
- finite numeric weights/mean/scale нужной длины, строго положительные scale;
- явно сохранённый finite threshold в диапазоне [0, 1], без fallback на default;
- отсутствие подмены зарезервированных полей через `extra` metadata.

Неизвестная/старая schema, invalid JSON, отсутствующая binding, несовпадение weights/config/vocabulary или feature order — `HeadInvalid`, контролируемая недоступность модели. Проверка SHA происходит **до** загрузки модели, затем ID сверяется повторно после load; lexical fallback не используется. CLI возвращает ошибку, а не trace или lexical ответ. Безопасность concurrent замены файлов не считается доказанной: рабочие артефакты должны быть неизменяемыми.

Текущие legacy aggregate features явно имеют schema `legacy-aggregate-v1-unaccepted`. Binding не делает их честными per-token M9-признаками и не превращает historical calibration в ground truth. При исправлении семантики/порядка признаков нужен новый schema ID и новая clean head; старую head нельзя просто переподписать.

## Acceptance остаётся отдельной

Synthetic tests создают искусственные assets, ловят mismatch/NaN/vector length/потерю tokenizer binding и проверяют mechanics на tiny random models. Это не измерение detector quality. Реальная поставка по-прежнему требует clean train/val head/encoder/остальных learned dependencies, полного provenance и всех зелёных acceptance workflows одного source/config SHA. Encoder-component repeat из `train-encoder.yml` не является такой head или поставкой. [Полный runtime provenance gate](runtime_provenance.md) требует все learned зависимости и подтверждает точные evidence bytes исходными CI Checks; один bundle/head SHA не заменяет цепочку. Legacy `run_model_eval.py` теперь явно retired до любых IO, replacement full head producer ещё отсутствует.
