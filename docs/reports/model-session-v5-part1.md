# Free operating points: all clean-lineage model families

**Best observed val F1, NOT a global optimum or independent validation.** Old F1/dev floors are not search constraints.

| Head | Model SHA prefix | Blend | Span TP/FP/FN/TN | F1 | Recall | TokenFPR | Dev old/multi | Runtime status |
|---|---|---:|---|---:|---:|---:|---|---|
| adapter-anchored/0 | 27affbf57ca5bfbd | 0.0 | 26/44/23/null | 0.436974790 | 0.530612245 | 0.298403483 | 28/28 + 18/20 | not deployable; archived score recheck only |
| adapter-original/0 | 274d80dd07152f84 | 0.0 | 26/44/23/null | 0.436974790 | 0.530612245 | 0.298403483 | 28/28 + 18/20 | not deployable; archived score recheck only |
| augmented/0 | fb21687d07dd34a3 | 0.1 | 25/47/24/null | 0.413223140 | 0.510204082 | 0.295210450 | 28/28 + 17/20 | actual val rechecked |
| augmented/1 | 7d8c824b249fbb22 | 0.1 | 25/47/24/null | 0.413223140 | 0.510204082 | 0.298403483 | 28/28 + 18/20 | actual val rechecked |
| augmented/2 | a2f6a6dff4a5bcc5 | 0.25 | 26/47/23/null | 0.426229508 | 0.530612245 | 0.320464441 | 28/28 + 17/20 | actual val rechecked |
| base177/0 | d1c4d4652a2cb115 | 0.1 | 25/48/24/null | 0.409836066 | 0.510204082 | 0.298403483 | 28/28 + 18/20 | not deployable; archived score recheck only |
| base177/1 | 4f81cf05ce655453 | 0.1 | 25/49/24/null | 0.406504065 | 0.510204082 | 0.303918723 | 28/28 + 18/20 | not deployable; archived score recheck only |
| base177/2 | f2df078a9e0358f6 | 0.1 | 26/44/23/null | 0.436974790 | 0.530612245 | 0.291436865 | 28/28 + 17/20 | not deployable; archived score recheck only |
| lexical/2 | 44095617b86f78f2 | 0.0 | 26/43/23/null | 0.440677966 | 0.530612245 | 0.285050798 | 28/28 + 17/20 | lexical control |
| original/0 | 8ee1c8b0836c609a | 0.1 | 25/47/24/null | 0.413223140 | 0.510204082 | 0.298403483 | 28/28 + 18/20 | actual val rechecked |
| original/1 | fcb6d1e4c9b7eff0 | 0.1 | 25/47/24/null | 0.413223140 | 0.510204082 | 0.298403483 | 28/28 + 18/20 | actual val rechecked |
| original/2 | 44095617b86f78f2 | 0.1 | 26/44/23/null | 0.436974790 | 0.530612245 | 0.298403483 | 28/28 + 18/20 | actual val rechecked |

All nonwinning blend cells, raw matrices, stability and penalty/Pareto curves are in head-reassessment-summary.json and per-worker receipts.
Held and blind candidate controls were not opened. Missing/failed workers are NOT negative quality results.

## Вывод части1

- [Основной CI47484044178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484044178),source `f7b6ca2`:12worker receipts,11различных learned models,45blend cells включая lexical. Все9forests повторены свежими estimator fits в независимых процессах; две прежние MLP оказались **разными**, обе сохранены. Все6tiny2 forest winners перепроверены через actual runtime. Для177M/MLP выполнена переоценка archived score tables; это не новая runtime-поставка и не снятие их speed/license ограничений.
- [Изолированное исправление lexical control47484708744](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484708744),source `bcd13f7`:первоначально alpha0 был применён к ensemble policy,а не к своим lexical cuts. Исправлена **только** эта строка,11learned models и semantic повторно не запускались. Retained lexical26/43/23,F1 .4406779661016949 воспроизведён.
- В ranked objective нет прежнего F1/dev `feasible`-бита. Только финальный winner ограничен tokenFPR≤.35; поисковые траектории имеют два soft penalties,несколько глобальных стартов,двухсторонние cut boundaries,совместные пары cuts и финальное уточнение по **всем** наблюдаемым порогам одного типа. Политика декодера одинакова; многомерный глобальный оптимум не доказан. Curves/stability/raw matrices опубликованы в per-worker CI receipts,не только winner.
- Лучший augmented head получил .4262295081967213 (26TP/47FP/23FN;alpha.25) вместо .423728813559322. Gain .002500695 к прежней augmented процедуре недостаточен,контроль .436974790 не превзойдён.177M quality-head также достиг .436974790,но не превзошёл tiny2 и не стал допустимым runtime. У обоих MLP лучший beta=0; лучший ненулевой beta дал .410256410 у раннего adapter и .4 у anchored adapter.
- После selector edits в основном CI **710passed/0failed/errors/skipped**,все4meaning tests,feature equality на150val+4synthetic:154pairs/8900tokens/3525candidates,byte-exact digest `6f601cc852a7b7297e99d52d19fc77ab9b46641cdeecaa1a34b975f02f45e8d0`. Это retained baseline,head/config/runtime не менялись. Его semantic32/32 подтверждён по агрегатам; исходы отдельных blind cases не разбирались и не использовались при выборе.

**Решение:** барьер был реальной ошибкой методики,но его снятие в данном ограниченном поиске не объяснило плато. Часть1 завершена; далее — заранее заявленная парная проверка с дообучением encoder. Held не открыт; ни один кандидат пока не продвинут. [Полный машиночитаемый срез](model-session-v5-part1-ci.json).
