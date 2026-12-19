# P4: хвосты P3 — C-only dev, НЕ результат

Сохранённые вероятности отдельных токенов frozen native профиля в разрешённых source-bound C evidence отсутствуют; token-run не строился.

| Вариант | TP | FP | FN | SpanF1 | tokenFPR | Статус |
|---|---:|---:|---:|---:|---:|---|
| Frozen candidate decoder, собственные C folds | 68 | 93 | 145 | .363636364 | .332068452 | измеренный baseline; не gap-эксперимент |
| gap-merge 0 | — | — | — | — | — | N/A: нет source-bound результатов соответствующего token-run |
| gap-merge 1 | — | — | — | — | — | N/A: нет source-bound результатов соответствующего token-run |
| gap-merge 2 | — | — | — | — | — | N/A: нет source-bound результатов и токенных вероятностей |
| union token-run + кандидаты | — | — | — | — | — | N/A: нет исходных token-run predictions и paired identities |

Счётчики baseline и состав источников: [P3](p3-c-only-fp-accounting.md), CI 49798728392, check 153425444158. P2a — max_spans/NMS/min_tokens, а не gap merge: [таблица](p2a-decoder-sweep.md). W3 token-run использует другой scorer, поэтому не подставлен в таблицу frozen native. Отсутствие в разрешённых источниках не является доказательством отсутствия каких-либо файлов вне них; закрытые источники не открывались.
