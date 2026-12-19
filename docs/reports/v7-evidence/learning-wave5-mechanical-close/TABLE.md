# V7 — wave5: фактические FULL5 результаты

## 1. Факты

Механическое закрытие завершено успешно: [run 49159935438](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49159935438), source `49f4ed128e9a0feae24ae6610bea781a2acdc64b`, attempt 1. Все шесть arms — folds 0–4, **551 пара / 213 gold-spans**; original A/C/T и знаменатели сохранены (negative tokens 13 440, positive tokens 7 396).

Новый CI-аудит прочитал исходные журналы 60 законченных шестиипоховых encoder-fits, 19 завершённых meta-матриц и финальный base5004 checkpoint. Приняты все завершённые компоненты; дообучена только отсутствовавшая base/outer4 meta-head (240 итераций), затем выполнен общий raw-bound collector. Новых encoder/lexical/IDF fits при закрытии — **0**.

**388 updates повторены из-за отката checkpoint, crash-recovery**: логический cursor5004, физические commits5392. Повторённый интервал835–1222 не считается новыми независимыми экспериментами. VAL/held не открывались.

## 2. Таблица

Primary — C-budget0.40; ниже приведён **фактический tokenFPR**, все primary строки допустимы по actualFPR≤0.40. Исторический GBM — другая3fold процедура, не paired сравнение.

|Arm / control|SpanF1|actual tokenFPR|Span TP / FP / FN|
|---|---:|---:|---|
|GBM historical, не paired|0.371560|0.376339|81 / 142 / 132|
|TV0/e6, stronger — frozen control|0.369231|0.313318|72 / 105 / 141|
|GBM+small|0.366492|0.307738|70 / 99 / 143|
|Base|0.335000|0.389881|67 / 120 / 146|
|GBM+small+base|0.316940|0.312500|58 / 95 / 155|
|Gold augmentation — experimental, без human review|0.337596|0.346949|66 / 112 / 147|
|Matched gold repeat|0.325926|0.363914|66 / 126 / 147|
|Start/end|0.339241|0.348586|67 / 115 / 146|
|Rebuilt GBM, native decoder control|0.325103|0.350521|79 / 194 / 134|
|Lexical-only, native frozen|0.332494|0.373140|66 / 118 / 147|
|Lexical-only, projection frozen|0.344304|0.388318|68 / 114 / 145|

### Чувствительности лучшего нового arm GBM+small

Те же заранее зафиксированные C-selection правила, не T-selected fallback. Значения actualFPR не подгонялись к .35/.38/.40.

|C-budget|SpanF1|actual tokenFPR|Span TP / FP / FN|
|---|---:|---:|---|
|0.35|0.335227|0.247173|59 / 80 / 154|
|0.38|0.338889|0.262351|61 / 86 / 152|
|0.4|0.366492|0.307738|70 / 99 / 143|

### Unrestricted — отдельно

Не участвуют в выборе bounded winner; превышение actualFPR0.40 не может быть исправлено выбором удачной чувствительности по T.

|Arm|SpanF1|actual tokenFPR|Span TP / FP / FN|
|---|---:|---:|---|
|gbm-small__max_span_f1|0.375000|0.488318|93 / 190 / 120|
|base__max_span_f1|0.350951|0.492857|83 / 177 / 130|
|gbm-small-base__max_span_f1|0.341151|0.489286|80 / 176 / 133|
|gold-augmentation__max_span_f1|0.357447|0.456622|84 / 173 / 129|
|gold-repeat-control__max_span_f1|0.321932|0.512202|80 / 204 / 133|
|start-end__max_span_f1|0.355805|0.609077|95 / 226 / 118|
|TV0/e6 stronger frozen|0.360714|0.620536|101 / 246 / 112|
|Lexical native frozen|0.352313|0.715848|99 / 250 / 114|
|Lexical projection frozen|0.360902|0.701935|96 / 223 / 117|

## 3. Вердикт

**Плато подтверждено в проверенных конфигурациях: лучший новый arm0.366492 не улучшил frozen TV0/e6=0.369231; ни0.372, ни0.45 не пройдены. Проверенные ансамбли выигрыша не дали.**

Общие слабости моделей и ограничение качества/количества обучающего сигнала — рабочая гипотеза для wave6, а не причинный вывод из одного F1. Автоматическое согласие правил/моделей/парафраз не будет названо human-human agreement или доказанным потолком0.45–0.50.

## 4. Wave6

Разрешена единая wave6: legal8k+8k / восемь edit types / TV≤.05; confidence+ensemble pseudo-label self-training с весами и контролем drift; независимые rule/model/paraphrase consistency checks gold. Сохранены действительно оставшиеся encoder-fusion комбинации без refit завершённых encoders. RusLawOD revision и ограниченный источник/лицензионный scope, оба notices и шесть исключений неизменны. Ручной review не выполнен.

Статус запуска wave6 обновляется в `data/v7_wave6_common_execution_receipt.json`. VAL — только после допустимого FULL5 winner>0.372 и новой команды пользователя; held закрыт.

## Evidence

- `learning-wave5-mechanical-close/authenticated-payloads.json`: bot/source/run-bound aggregate frames и три native artifact identities.
- `learning-wave5-mechanical-close/raw-audit.json`: новый CI raw audit, 60fits/19heads/base5004.
- `learning-wave5-mechanical-close/result.json`, `VERDICT.json`: аутентифицированные декодированные копии CI aggregates. Canonical comment transport меняет порядок JSON-ключей: эти файлы структурно идентичны исходным, но не выдаются за исходные byte-for-byte artifact files.
- SHA256 **исходного artifact `OOF/result.json`** (зафиксирован CI verdict): `d778e33a665f4fd3bed8ab16cd9b0ec388bde7f8708901d8bccd3c675aa14c52`. Матрицы, predictions, журналы, checkpoint и plaintext inputs остаются только в native CI artifacts.
