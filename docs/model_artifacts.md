# Encoder/head binding — fail closed

Задачи #24/#32/#37. Проверка совместимости артефактов — **не** подтверждение качества, происхождения всех весов или выполнения всех product gates. CI-fitted development head теперь поставляется (раздел PR50 ниже), но принятой full-runtime contract lineage пока нет; старый путь `run_model_eval.py` не является разрешённым clean trainer. Это не пересмотр структурного закрытия M19/#26.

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


## PR50 token-five-v2 delivery (supersedes legacy feature semantics above)

`spanver/model_features.py` now computes attention share, normalized document-attention entropy and cosine, plus explicitly lexical token-specific document overlap and epistemic-cue membership. It no longer aliases aggregate number_missing as overlap or stem_support as uncertainty. Source offsets cover every answer encoder token; per-candidate summaries are derived from those rows. Meaning tests include supported vs missing numbers, subwords, cue locality, uniform vs concentrated attention, cosine direction and multi-window coverage. Old heads/caches with legacy schema are invalid.

CI-trained `spanver/model_head.json` is bundled in the Python ZIP and bound to the exact frozen encoder/tokenizer/schema and lexical component. `--backend model --weights models/rubert-tiny2` selects lexical+model ensemble, not pure head replacement. The stdlib lexical backend remains the default. This does not produce `data/runtime_provenance.json` or authorize held.

`spanver/share_calibration.json` now ships the **lexical** `sentence-copy-novelty-v1` synthetic source-mixture estimator in BOTH backends. This supersedes the failed two-curve experiment; it does not claim AI authorship or acceptance of a model-specific estimator. Original independent CI fit47249260028: val max error.05, mixture-LOO0, source-group-LOO0 across the original12/6 source groups and all90 quarter mixtures. Actual runtime CI47251001661 verified exact config/source identity, both routes, all30 withheld mixtures and empty input. See `data/share_calibration_evidence.json` and [the scoped M8 delivery report](reports/model-session-v2-results.md). Model estimator remains `experimental_not_shipped`; successful calibration under the user-approved synthetic scope is not full model/product acceptance.

## PR50 v4 continuation: class decoder, not a new promoted encoder

The actual larger-encoder study is [measured and negative](reports/encoder-swap-v3.md):177M ruBERT-base int8 fits reproduce, but no≥2pp gain and50k/1k regression. That encoder is **not promoted**; its metadata/license remains unresolved. Do not describe prior tiny2 adapters as the requested replacement study.

The active tiny2 learned head tensors/trees are unchanged (learned model SHA235c3730…); only the CI-selected v4 independent-unit policy and matching span confidence change. Val/dev-only source47358080974, head SHA8a57d1a1…/lexical config SHAf5389afb…. Both exact hashes/full CI raw matrices and residual limitations are recorded in data/{model_head_evidence,decoder_selection_evidence}.json.20new multi-error dev controls were frozen at0ca523c before selection. Renewed semantic/delivery follows the freeze, never selects it. This remains development delivery: valF1.43697<session.47, no held/full-runtime provenance acceptance or M19/#26 reopening. Timing methodology is published separately in protocol.md; warm success does not waive cold failure.

Post-freeze receipts at source `03fa9ec`: [final CI report](reports/model-session-v3-results.md), [aggregate JSON](reports/model-session-v3-ci.json). Both backends pass semantic 32/32 (clean 8/error 24); model delivery passes 654 regressions / 0 skipped, full separate-instance feature equality and offline CLI. This does **not** satisfy the session: val F1 .436974790 < .47, new multi-error dev 18/20 (lexical 17/20), model warm1k .056003322 s and cold50k 1.967544986 s remain failures. Exact head/config/encoder/package bytes are unchanged after that control. No held, #25 publication/retry, encoder promotion or merge.
