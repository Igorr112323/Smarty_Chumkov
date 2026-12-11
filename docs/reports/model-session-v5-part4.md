# V5 Part4 — точный compiled repair: ускорение частичное, цели FAIL

[CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680), source `40cf4484ac28fb1245ab99acf78f73fed4ea487f`, artifact15920052171 (`exact-compiled-runtime-repair`,434013178B). Спецификация до измерений: [#28/7433279665](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7433279665). Экспорт/profile/timing выполнены только после завершённого Part3 receipt47488751524. Не выполнялись task fit,изменение gold или blind/held read.

## Подлинные изменения и exactness

- Specialized forests: числовые tree branches специализируются в static templates,без перестановки сложений/float arithmetic. Из модели принимаются только валидированные finite numeric literals и ограниченная tree topology; не исполняется пользовательский source. Оба старых интерпретатора сохранены для независимого сравнения.
- Equal-length batching:1–8совместимых **unpadded** joint inputs в8-window blocks; request-local content-keyed document tokenization. Все исходные answer tokens/windows/retrieval inputs сохранены. Ни глобального Torch/HF patch,ни cross-request text cache,ни снижения precision/coverage.
- Combined включает оба. Профиль снят до repair на compiled baseline и после на заранее выбранном combined,не выбранном по самому удачному timing.

На **каждом** из4вариантов: отдельный original HF reference,202pairs=150val+48declareddev+4synthetic,9381tokens/3760candidates. Полные пятиканальные токены,lexical/head feature rows и scored tables **byte-identical**,не просто близкие F1. Digest features `d4cd02cec3927ad3b9274fdc0dba8b77bd25f5ac0938592ec2b39166c8fdbc0d`; scored tables `1c90b457c5bd0bc75f99937a665123edd4a70bfc21cd4bb6e7fa1c2735585c43`. Exact same unique original neural input sets; forward coverage не урезано. Actual val26/44/23,F1 .4369747899159664,FPR .2984034833091437 на каждом варианте.

Без batching267runtime single forwards (original268; разрешён exact repeated-input reuse). С batching258batch calls:256singleton,одна batch8 и одна batch3,то есть267encoded inputs. В1k profiling scenario остался **один** neural forward; у batching нет магического выигрыша там,где нечего объединять. Это реальные CI counts,не догадка по количеству кандидатов.

## Однократные исходные gate benchmarks

Все исходные6сценариев,5warm samples при<2M и1при2M,полные lists в receipt. По одному unchanged benchmark invocation на вариант; ничего не повторялось для удачного шума.

| Вариант | Init-only, отдельный fresh worker | Cold1k | Warm1k max | Cold50k | Warm50k max | Warm both2M |
|---|---:|---:|---:|---:|---:|---:|
|baseline-frozen|1.455012999s|1.505350411s|0.058492194s|1.721245700s|0.320596084s|11.032903174s|
|specialized-forests|1.562566236s|1.571861163s|0.048824949s|1.837962929s|0.309792824s|11.075789165s|
|equal-length-batches|1.378508430s|1.455479681s|0.053516942s|1.684034226s|0.334387399s|10.907028770s|
|combined|1.614074415s|1.646642648s|0.048671961s|1.822888524s|0.317932572s|10.824478538s|

**Все4варианта FAIL warm1k≤.03 и cold50k≤1.** Исходный более строгий1k≤.025 также FAIL. Warm50k≤.8 и все2M≤45 проходят в этом CI. Combined уменьшил worst-warm1k .058492194→.048671961с,но cold50k .1с хуже same-job baseline (1.721245700→1.822888524с); все sample values сохранены. Это не кандидат на продвижение и не «скорость закрыта». Предыдущие31.7мс/.9327с из CI47476500663 — отдельное железо/run,их нельзя подставить вместо новых measured FAIL или повторить прогон до их возвращения.

## Профиль: старт не объясняет warm-проблему

CProfile — отдельные workers с overhead, **не gate timings**. В combined warm1k profiled total .069543236с: neural forward cumulative .023546079с,precision.apply .016381224с,lexical scorer .013977293с. Это вложенные cumulative times,их нельзя бездумно складывать или выдавать за физическую нижнюю границу. До специализации model_risk занимал .006558797с cumulative,после этот dictionary tree walk устранён; остаются neural/precision/normalization/stemming и checks. Нельзя объяснить48.67мс уже прогретого запроса только torch-import/startup.

Init-only измерен **отдельно** с тем же pre-timer `spanver.module` import,без текста/forward/скрытого warmup. Он не вычитается из gate и не является «cold−warm» догадкой. Обработка initialized service включает обычные artifact membership/stat/SHA checks,токенизацию,все признаки/decoder и ai_share. Методика и все четыре пары initialization/cold/warm внесены в [`docs/protocol.md`§9.1](../protocol.md),без изменения version1.0.0,limits или timers.

**770CI regressions passed/0failed/0skipped**. Отдельный unmarked feature proof154pairs тоже PASS. `all_pass=true` — completed export/proof/measurement campaign; все speed checks явно false. Не доказана невозможность любых будущих оптимизаций: завершена эта ограниченная реальная попытка,численные цели остаются незакрыты. Paired не скрыт: он отклонён по качеству,его полноценный current-integrity timing опубликован в Part3; никакой paired fit заново не делался.

## Консервативное решение до blind

Никакая новая архитектура,условие или boundary policy не приняты. Default HF/head/config остаются retained. Все runtime accelerators opt-in,автоматически не включаются. Для единственного aggregate-only post-freeze **функционального**,не performance/deployment,контроля заранее фиксируется exact combined artifact:

- head `combined/retained-ensemble/model_head.json`,SHA `e767c30b14c4d1a51c96824c052d5bfe6aa56d1ce31437d27e95fffd4b6ddd7c`;
- encoder `combined/bundle`,bundle SHA `fd641771e2de02c264f1cdf3209bcb7ef59b54d98c00ed2803ca76ef1c4ac01e`.

Этот выбор не объявляет его passing speed winner: таких **нет**. Он проверяет функциональную сохранность самой полной выполненной repair при прежних quality parameters; после blind32 не будет настройки/выбора другой политики. Финальная поставка/PR50 не продвигаются автоматически даже при32/32. Held не открывается.

[Полный CI receipt,4×6сценариев/все warm samples/SHA/parity/profiles](model-session-v5-part4-ci.json).
