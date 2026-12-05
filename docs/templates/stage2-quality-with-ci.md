# Шаблон отчёта этапа 2: качество — точка и интервал

**Это шаблон будущего контроля. Held сейчас не открыт и не оценён.** Пустые
поля ниже не нули, не уже полученные результаты и не разрешение inference.

## До открытия контроля

- Explicit authorization /freeze receipt: `<reference>`.
- Candidate /source /encoder /data /evaluator /policy SHA: `<immutable pins>`.
- Reference comparator, если заранее разрешён: `<frozen identity or none>`.
- Никакого tuning, выбора модели, просмотра case outcomes или изменения gold
  после held. Единожды сохранённые predictions можно пересчитать bootstrap без
  новых вызовов модели; это не новый запуск контроля.
- Метод заранее:20 000 whole-pair bootstrap draws, seed20261203,95% percentile
  intervals. На пару переносятся все её gold/predicted spans и tokens целиком.
  Если общие документы создают кластеры — document-component cluster sensitivity
  отдельно, не замена более удобным интервалом после получения результата.
- Point metrics — неизменённый protocol1.0.0, inclusive coordinates, IoU≥.5,
  prediction-order greedy matching и прежний `\S+` token universe.

## Таблица для заказчика

| Набор /замороженный вариант | Пар /gold spans | SpanF1, точка [95% CI] | tokenFPR, точка [95% CI] | Raw span TP/FP/FN | Raw token TP/FP/FN/TN |
|---|---|---|---|---|---|
| VAL, development /selected policy | `<n /g>` | `<point [lo;hi]>` | `<point [lo;hi]>` | `<counts>` | `<counts>` |
| Held, единственный заранее frozen candidate | `<n /g>` | **`<point [lo;hi]>`** | **`<point [lo;hi]>`** | `<counts>` | `<counts>` |
| Held comparator, только если заранее разрешён | `<same n /g>` | `<point [lo;hi]>` | `<point [lo;hi]>` | `<counts>` | `<counts>` |

Если comparator есть: paired ΔSpanF1=`<point [95% CI]>`, paired ΔtokenFPR=
`<point [95% CI]>`, multiplicity policy=`<preregistered family>`; не сравнивать
значимость по одному лишь пересечению двух отдельных CI. При малом числе gold
ошибок дополнительно показать effective pair/document count и ширину CI.

## Как читать результат

«На фиксированном контроле получена точка `<x>`,95% CI `[<l>;<u>]`.
Это uncertainty от состава наблюдаемых пар при неизменных labels/model/policy,
не95% вероятность, что истинное значение лежит в данном фиксированном интервале.
CI не включает training-seed variation, annotation error или смену домена».

Отдельно указать zero-denominator draws, bootstrap seed/resamples, interval
method, denominator, source/run SHA и raw matrices. VAL многократно использован
для selection: его CI условный/оптимистичный, не независимая оценка. Разница,
интервал которой включает0, **не доказательство эквивалентности**.

Отдельно показать point gate, interval uncertainty и final acceptance. Point
F1 выше целевого или point FPR ниже порога не превращает широкий CI в proof.
Не обещать заранее, что held подтвердит VAL, или что точный refit означает
новые human agreement/quality/speed/originality certificates.
