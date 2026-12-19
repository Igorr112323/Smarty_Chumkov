# Speed gates · документальная сверка без нового benchmark

Источник методики — [protocol §9/9.1](../protocol.md#91-v5-реальная-попытка-compiled-repair-и-незакрытые-ограничения)
и `tools/benchmark_protocol.py`. В отчётной фазе их bytes, timer, scenarios,
sampling и numerical gates **не изменяются**. CI сборки этапа1 сверяет все
source pins закрытого V6, включая этот исходный protocol; старый plan не repin-ится.

| Условие | Неизменённое определение |
|---|---|
| Исходные warm gates | 1k≤.025с;50k≤.8с;все2M scenarios≤45с |
| Дополнительные session gates | 1k≤.03с;50k≤1с;все2M scenarios≤60с |
| Cold50k | Отдельно≤1с; не заменяется warm или init-only |
| Warm statistic | Max всех5 samples для коротких scenarios,1sample для2M; не лучший/median |
| Cold timer | После предварительного module-import/создания fixture; model import/SHA/load/первый полный запрос внутри |
| Init-only | Отдельный fresh worker без запроса; диагностика, не вычитание из cold |
| OS cache | Python/model caches cold в новом процессе; disk/page cache не гарантированно очищен |
| Scenarios | answer1k/10k/50k/2M,document2M+short answer,оба2M; не исключать проваленный |
| Reuse | Только проверенные immutable resources и request-local input reuse; не cache пользовательских ответов между запросами |
| Accuracy/integrity | Полные окна/retrieval/features/spans не сокращаются для ускорения |
| Неуспех | FAIL сохраняется; нет relabel initialization/processing в приёмку |

Измеренная compiled-repair серия и все samples:
[CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680),
[первичный aggregate](../reports/model-session-v5-part4-ci.json).
Она закончилась без model warm1k/cold50k PASS. Более поздний failed speed gate
не стирается этой исторической серией. Её timing не переносится на V6 stack
или современные encoders и не доказывает архитектурный lower bound.

Этот checklist завершает **документацию**, а не оптимизацию или приёмку скорости.
Новый benchmark/repair здесь не запускается; никаких мягких лимитов вместо
зафиксированных gates не вводится.
