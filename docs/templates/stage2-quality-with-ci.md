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

## интерпретация результата с учётом доверительного интервала

Например, **F1=.48,95% CI [.42;.55]** означает: на данных данного контроля
получена точечная оценка.48, а при повторном наборе сравнимых целых пар возможна
существенная выборочная вариация. Это **не гарантия F1=.48** на каждом будущем
наборе/документе и не обещание минимум.48. Интервал [.42;.55] совместим и с
заметно более низким, и с более высоким качеством в рамках принятой модели
resampling. В frequentist трактовке95% относится к процедуре построения
интервалов в повторяемых исследованиях, а не к95% вероятности для уже
фиксированного параметра внутри именно этого интервала.

Если целевой gate=.50, точка.48 не проходит point gate; то, что верхняя граница
выше.50, не доказывает прохождение. Если point gate=.45, точка проходит его,
но нижняя граница.42 не даёт гарантии population F1≥.45. Обязательно отделять
point decision, statistical uncertainty и product acceptance. Для сравнения
моделей нужен **парный интервал разности**, а не только два отдельных CI.

TRAIN OOF защищает от собственного in-sample fit, но не исправляет неверные
labels. Указать outer/inner grouping, способ выбора порогов и multiplicity;
отдельно назвать оптимизм recipe/policy selection. A/B κ, долю изменённых
сопоставимых labels и sampling CI нельзя выдавать за одно и то же «измерение
шума». Не обещать ширину будущего held CI заранее; подготовка этого раздела
не открывает held и не разрешает его использование для настройки.
