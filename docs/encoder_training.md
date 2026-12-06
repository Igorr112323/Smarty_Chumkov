# Протокол clean encoder experiment v1

Фиксируется **до первого fit**. Реализация: `tools/encoder_training.py`; entrypoint: `tools/train_local_model.py`. Задачи: #26 (M19 lineage), #37 (encoder repeat), #24 (будущая head). Это отдельный **encoder component candidate**, не новый принятый backend и не «ruSciBERT».

## Входы и границы

- Только registry, проверенный `tools/training_registry.py`: SHA frozen manifest/CI approval, точные train/val SHA и роли строк. `--data`, legacy gold, `--weights`/checkpoint и warm start не поддерживаются.
- Обучение использует только train; val используется для раскрытого диагностического результата, **не** выбора архитектуры, checkpoint, числа эпох или порога в этом эксперименте. Нет early stopping. Никакого held context, доступа, inference или настройки.
- Каждый fit создаёт все embedding/attention/FF/classifier параметры через `local_model.create` с нуля. Старые `models/local_encoder.pt`, HF weights, ranker/v26 и caches не используются для обучения/предсказаний. Hash исходного кода может включать bundled assets как provenance, это не их загрузка в модель.
- Выход — новый пустой каталог `out/` либо внешний experiment directory. Запись поверх runtime, datasets/evidence или reuse старого fit запрещены. Никакого автоматического promotion.

## Фиксированный baseline

Это небольшой символьный encoder для проверки чистой воспроизводимой цепочки, **не обещание достаточной русскоязычной семантики или финальной архитектуры**. Vocabulary — объявленный в коде `spanver-char-encoder`, не vocabulary/weights внешней модели. Конфигурация: dim 64, 2 attention blocks, 4 heads, FF 128, 256 positions; dropout отсутствует. PAD keys маскируются в attention и при обучении, и при загрузке. Checkpoint содержит только tensors/примитивы и загружается с `weights_only=True`.

Примеры — неизменённая вселенная `audit-candidates-v1`, inclusive IoU ≥ 0.5 для binary label. В train выбирается до 3 candidates каждого класса на пару по SHA256(pair_id, start, end), без legacy learned score. В val оцениваются **все** candidates исходного ответа в исходном порядке, без gold-based sampling; пары/неудобные кандидаты не исключаются.

Для каждого fragment берётся окно документа 160 символов, stride 80, с максимальным пересечением уникальных lowercase `\w+` слов; первое окно разрешает ties. В encoder поступают до 160 document и 80 fragment символов плюс CLS/SEP. Усечение явно подсчитывается; оно может терять информацию и не выдаётся за полную обработку текста.

Seed 0; CPU, 1 torch thread; 3 эпохи; batch 16; Adam lr 0.001, betas (0.9, 0.999), eps 1e-8, weight_decay 0. Train loss — inverse-frequency class-weighted cross entropy; val loss — unweighted cross entropy. Порог binary classification фиксирован 0.5; grid отсутствует. Версии CPU torch/numpy и транзитивные зависимости закреплены в `requirements-train-encoder.txt`; фактические версии раскрываются в отчёте.

Все эти числа — **параметры эксперимента, не измерения качества**. Изменение требует нового versioned protocol/PR и раскрытия причины, не подбора по held или semantic acceptance.

## Доказательство повторяемости

`train-encoder.yml` вручную выполняет два отдельных процесса fresh fit в независимых каталогах. Verifier заново загружает утверждённый train/val registry, строит первоначальную модель из seed, проверяет initial/final tensor SHA, architecture/vocabulary, код/данные/окружение и byte-identical checkpoint. Затем **из каждого сохранённого checkpoint** пересчитывает весь val diagnostic и его SHA; сравнивает неокруглённые TP/FP/FN/TN, формулы и loss. Missing/tampered/mixed-source результаты не принимаются. PR policy/обычный CI используют только временные synthetic fixtures.

```sh
python -m pip install -r requirements-train-encoder.txt
python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
python tools/train_local_model.py --registry out/data --out out/encoder/first --reason 'Fresh encoder component, no held'
python tools/train_local_model.py --registry out/data --out out/encoder/second --reason 'Fresh encoder component, no held'
# Официальный repeat-verifier требует GitHub manual CI identity; локально не подделывать env.
gh workflow run train-encoder.yml --ref arena/a09b0669-smarty-chumkov \
  -f reason='Fresh encoder component repeat on approved train/val, no held'
```

## Что не закрывается

Candidate confusion matrix измеряет **классификацию candidates**, а не contract Span/Token/Answer F1/FPR. Здесь нет product span decoder, `model_head.json`, проверенной ai_share calibration, M9 acceptance, full model delivery или speed acceptance. Нельзя переносить эти числа в M1–M6/M7/M8/M10–M20 либо считать весь runtime чистым. Legacy lexical/local/v26/calibration остаются отдельными нерешёнными зависимостями.

Даже зелёный repeat report явно содержит `runtime_promoted=false`, `complete_runtime_provenance=false`, `quality_acceptance=false`, `held_inference_authorized=false`; он не создаёт `data/runtime_provenance.json` и не разрешает held quality. Изменение padding mask не очищает сохранённые старые веса; они по-прежнему не допускаются к acceptance.
