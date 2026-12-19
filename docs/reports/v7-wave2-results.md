# V7 — фактические числа волны 2

## 1. Факты

- Общий pretrain: **5004/5004 updates**, **20016 unique synthetic × 2 epochs = 40032 presentations**, 0 gold в pretrain. Выполненный префикс не повторялся.
- Fold-отчёты: **40/40**; полные OOF: **8/8**. Подтверждений первого train-update по сохранённым fit-журналам: **40/40**; статус DAG не заменяет запись в логе.
- Исходный незавершённый fold: **ce-w2-e6-goldstyle / outer1**, job147196921686. GitHub annotation: **hosted runner lost communication with the server**. Python traceback и fold-артефакт не сохранены; причину потери связи глубже этой записи установить нельзя.
- Продолжение только этого fold: [run48223495408](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48223495408), job148029316220 **SUCCESS**; profile-collector148135849388 и all8-collector148136662893 **SUCCESS**. Остальные 39 обученных folds и общий initializer сохранены.
- После продолжения незавершённых/failed gold folds **0**, skipped gold matrix jobs **0**. Исходный failed job147196921686 остаётся в истории. Skipped: невыбранные stage-режимы; в finish также замороженный code gate и уже выполненные synthetic sections0/1. Полный список с job IDs и причинами: [финальная квитанция](../../data/v7_learning_wave2_complete_receipt.json).
- Все40 первых gold train-updates /160 base commits подтверждены [сохранёнными batch_committed-журналами](v7-evidence/learning-wave2-005/first-train-updates-40.json). Replacement: artifact16260846350, archive SHA256 `9100a2909a2261efbc22ca85eb974126a90d5ebc3d5a62e5ab110964353435a3`; записи update1 находятся на строке2 всех четырёх fit-журналов. [Все8 полных OOF: исходный aggregate](v7-evidence/learning-wave2-005/all8-full-OOF.json).
- Данные A/C/T и raw-матрицы остаются в CI; held/VAL не открывались.

## 2. Таблица волны 2

**C-budget**: политика выбрана только на C при calibration tokenFPR≤.35; в таблице — фактический OOF tokenFPR. **maxF1**: отдельный C-only максимум SpanF1 без FPR-фильтра; контракт он не отменяет.
Честный stacking: 3 отдельных inner-A encoder/lexical/IDF fits + refit-A на каждый outer fold. Исторический GBM — другая процедура, не paired comparison.

### Полные OOF — лучшие C-budget arms при actual tokenFPR≤.40

|Профиль, 5/5 folds|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|
|---|---|---:|---:|---|
|GBM anchor (исторический)|stack_gbm|0.371560|0.376339|81–142–132|
|ce-w2-e5-minimal|blend50:50 / C-budget|0.307359|0.335640|71–178–142|
|ce-w2-e5-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e5-minimal|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e5-goldstyle|blend80:20 / C-budget|0.307329|0.355580|65–145–148|
|ce-w4-e6-minimal|stack-native+DL / C-budget|0.320700|0.268155|55–75–158|
|ce-w4-e6-goldstyle|stack-native+DL / C-budget|0.317808|0.340327|58–94–155|
|ce-w2-e6-goldstyle|stack-native+DL / C-budget|0.354571|0.303869|64–84–149|
|focal-w4-e5-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|

### Полные OOF — отдельные C-only maxSpanF1, без FPR-фильтра

|Профиль, 5/5 folds|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|
|---|---|---:|---:|---|
|ce-w2-e5-minimal|stack-native+DL / maxF1|0.378871|0.688616|104–232–109|
|ce-w2-e5-goldstyle|stack-native+DL / maxF1|0.384906|0.611682|102–215–111|
|ce-w4-e5-minimal|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e5-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e6-minimal|stack-native+DL / maxF1|0.376271|0.683631|111–266–102|
|ce-w4-e6-goldstyle|stack-native+DL / maxF1|0.373002|0.665253|105–245–108|
|ce-w2-e6-goldstyle|stack-native+DL / maxF1|0.384134|0.558482|92–174–121|
|focal-w4-e5-goldstyle|stack-native+DL / maxF1|0.385356|0.554315|100–206–113|

### Все доступные folds: один и тот же C-budget arm внутри профиля

Arm выбран по OOF-профилю для этой описательной таблицы; отдельные T-folds не выбирали собственный «лучший arm».

|Профиль / fold|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|
|---|---|---:|---:|---|
|ce-w2-e5-minimal / 0|blend50:50 / C-budget|0.351648|0.426767|16–37–22|
|ce-w2-e5-minimal / 1|blend50:50 / C-budget|0.169014|0.267454|6–30–29|
|ce-w2-e5-minimal / 2|blend50:50 / C-budget|0.370370|0.389347|20–37–31|
|ce-w2-e5-minimal / 3|blend50:50 / C-budget|0.280000|0.324540|14–45–27|
|ce-w2-e5-minimal / 4|blend50:50 / C-budget|0.326087|0.268282|15–29–33|
|ce-w2-e5-goldstyle / 0|lexical-native / C-budget|0.281250|0.325701|9–17–29|
|ce-w2-e5-goldstyle / 1|lexical-native / C-budget|0.237288|0.227354|7–17–28|
|ce-w2-e5-goldstyle / 2|lexical-native / C-budget|0.376471|0.415979|16–18–35|
|ce-w2-e5-goldstyle / 3|lexical-native / C-budget|0.213333|0.325153|8–26–33|
|ce-w2-e5-goldstyle / 4|lexical-native / C-budget|0.385542|0.305759|16–19–32|
|ce-w4-e5-minimal / 0|lexical-native / C-budget|0.281250|0.325701|9–17–29|
|ce-w4-e5-minimal / 1|lexical-native / C-budget|0.237288|0.227354|7–17–28|
|ce-w4-e5-minimal / 2|lexical-native / C-budget|0.376471|0.415979|16–18–35|
|ce-w4-e5-minimal / 3|lexical-native / C-budget|0.213333|0.325153|8–26–33|
|ce-w4-e5-minimal / 4|lexical-native / C-budget|0.385542|0.305759|16–19–32|
|ce-w4-e5-goldstyle / 0|blend80:20 / C-budget|0.285714|0.395184|11–28–27|
|ce-w4-e5-goldstyle / 1|blend80:20 / C-budget|0.184615|0.270319|6–24–29|
|ce-w4-e5-goldstyle / 2|blend80:20 / C-budget|0.354167|0.496249|17–28–34|
|ce-w4-e5-goldstyle / 3|blend80:20 / C-budget|0.240964|0.269018|10–32–31|
|ce-w4-e5-goldstyle / 4|blend80:20 / C-budget|0.411765|0.376143|21–33–27|
|ce-w4-e6-minimal / 0|stack-native+DL / C-budget|0.393939|0.343071|13–15–25|
|ce-w4-e6-minimal / 1|stack-native+DL / C-budget|0.081633|0.231293|2–12–33|
|ce-w4-e6-minimal / 2|stack-native+DL / C-budget|0.272727|0.104651|9–6–42|
|ce-w4-e6-minimal / 3|stack-native+DL / C-budget|0.300000|0.391718|12–27–29|
|ce-w4-e6-minimal / 4|stack-native+DL / C-budget|0.463415|0.243601|19–15–29|
|ce-w4-e6-goldstyle / 0|stack-native+DL / C-budget|0.426667|0.475326|16–21–22|
|ce-w4-e6-goldstyle / 1|stack-native+DL / C-budget|0.111111|0.230934|3–16–32|
|ce-w4-e6-goldstyle / 2|stack-native+DL / C-budget|0.337349|0.358215|14–18–37|
|ce-w4-e6-goldstyle / 3|stack-native+DL / C-budget|0.259740|0.357669|10–26–31|
|ce-w4-e6-goldstyle / 4|stack-native+DL / C-budget|0.394737|0.276051|15–13–33|
|ce-w2-e6-goldstyle / 0|stack-native+DL / C-budget|0.352941|0.417687|12–18–26|
|ce-w2-e6-goldstyle / 1|stack-native+DL / C-budget|0.196078|0.119943|5–11–30|
|ce-w2-e6-goldstyle / 2|stack-native+DL / C-budget|0.344828|0.433983|15–21–36|
|ce-w2-e6-goldstyle / 3|stack-native+DL / C-budget|0.285714|0.290798|10–19–31|
|ce-w2-e6-goldstyle / 4|stack-native+DL / C-budget|0.517647|0.267824|22–15–26|
|focal-w4-e5-goldstyle / 0|lexical-native / C-budget|0.281250|0.325701|9–17–29|
|focal-w4-e5-goldstyle / 1|lexical-native / C-budget|0.237288|0.227354|7–17–28|
|focal-w4-e5-goldstyle / 2|lexical-native / C-budget|0.376471|0.415979|16–18–35|
|focal-w4-e5-goldstyle / 3|lexical-native / C-budget|0.213333|0.325153|8–26–33|
|focal-w4-e5-goldstyle / 4|lexical-native / C-budget|0.385542|0.305759|16–19–32|

### Все arms полных OOF: stacking, blend, lexical-only и DL controls

|Профиль|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|
|---|---|---:|---:|---|
|ce-w2-e5-minimal|DL / C-budget|0.251572|0.320908|60–204–153|
|ce-w2-e5-minimal|DL / maxF1|0.362694|0.608780|105–261–108|
|ce-w2-e5-minimal|DL / short-control / C-budget|0.101898|0.325967|51–737–162|
|ce-w2-e5-minimal|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w2-e5-minimal|blend50:50 / C-budget|0.307359|0.335640|71–178–142|
|ce-w2-e5-minimal|blend50:50 / maxF1|0.374269|0.547247|96–204–117|
|ce-w2-e5-minimal|blend80:20 / C-budget|0.270000|0.311310|54–133–159|
|ce-w2-e5-minimal|blend80:20 / maxF1|0.365942|0.719271|101–238–112|
|ce-w2-e5-minimal|blend90:10 / C-budget|0.288714|0.298810|55–113–158|
|ce-w2-e5-minimal|blend90:10 / maxF1|0.309160|0.648958|81–230–132|
|ce-w2-e5-minimal|blend95:5 / C-budget|0.278351|0.286979|54–121–159|
|ce-w2-e5-minimal|blend95:5 / maxF1|0.319549|0.647991|85–234–128|
|ce-w2-e5-minimal|blend95:5 / short-control / C-budget|0.287037|0.335193|62–157–151|
|ce-w2-e5-minimal|blend95:5 / short-control / maxF1|0.358696|0.664435|99–240–114|
|ce-w2-e5-minimal|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w2-e5-minimal|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w2-e5-minimal|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w2-e5-minimal|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w2-e5-minimal|stack-native+DL / C-budget|0.290503|0.303274|52–93–161|
|ce-w2-e5-minimal|stack-native+DL / maxF1|0.378871|0.688616|104–232–109|
|ce-w2-e5-minimal|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w2-e5-minimal|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w2-e5-minimal|stack-token / C-budget|0.273731|0.311384|62–178–151|
|ce-w2-e5-minimal|stack-token / maxF1|0.371380|0.677753|109–265–104|
|ce-w2-e5-minimal|stack-token / short-control / C-budget|0.127557|0.285714|53–565–160|
|ce-w2-e5-minimal|stack-token / short-control / maxF1|0.347044|0.998958|135–430–78|
|ce-w2-e5-goldstyle|DL / C-budget|0.251012|0.349702|62–219–151|
|ce-w2-e5-goldstyle|DL / maxF1|0.333901|0.578795|98–276–115|
|ce-w2-e5-goldstyle|DL / short-control / C-budget|0.110039|0.342932|57–766–156|
|ce-w2-e5-goldstyle|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w2-e5-goldstyle|blend50:50 / C-budget|0.285714|0.359821|66–183–147|
|ce-w2-e5-goldstyle|blend50:50 / maxF1|0.356506|0.678423|100–248–113|
|ce-w2-e5-goldstyle|blend80:20 / C-budget|0.257471|0.338095|56–166–157|
|ce-w2-e5-goldstyle|blend80:20 / maxF1|0.349908|0.693304|95–235–118|
|ce-w2-e5-goldstyle|blend90:10 / C-budget|0.262887|0.305804|51–124–162|
|ce-w2-e5-goldstyle|blend90:10 / maxF1|0.380000|0.603646|95–192–118|
|ce-w2-e5-goldstyle|blend95:5 / C-budget|0.281081|0.311458|52–105–161|
|ce-w2-e5-goldstyle|blend95:5 / maxF1|0.368421|0.693080|98–221–115|
|ce-w2-e5-goldstyle|blend95:5 / short-control / C-budget|0.259434|0.306473|55–156–158|
|ce-w2-e5-goldstyle|blend95:5 / short-control / maxF1|0.352159|0.732589|106–283–107|
|ce-w2-e5-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w2-e5-goldstyle|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w2-e5-goldstyle|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w2-e5-goldstyle|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w2-e5-goldstyle|stack-native+DL / C-budget|0.293255|0.263988|50–78–163|
|ce-w2-e5-goldstyle|stack-native+DL / maxF1|0.384906|0.611682|102–215–111|
|ce-w2-e5-goldstyle|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w2-e5-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w2-e5-goldstyle|stack-token / C-budget|0.278261|0.360045|64–183–149|
|ce-w2-e5-goldstyle|stack-token / maxF1|0.342561|0.650670|99–266–114|
|ce-w2-e5-goldstyle|stack-token / short-control / C-budget|0.111369|0.324107|48–601–165|
|ce-w2-e5-goldstyle|stack-token / short-control / maxF1|0.348387|0.997396|135–427–78|
|ce-w4-e5-minimal|DL / C-budget|0.251101|0.315476|57–184–156|
|ce-w4-e5-minimal|DL / maxF1|0.324324|0.607664|96–283–117|
|ce-w4-e5-minimal|DL / short-control / C-budget|0.105055|0.338393|53–743–160|
|ce-w4-e5-minimal|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w4-e5-minimal|blend50:50 / C-budget|0.291304|0.343378|67–180–146|
|ce-w4-e5-minimal|blend50:50 / maxF1|0.360078|0.571577|92–206–121|
|ce-w4-e5-minimal|blend80:20 / C-budget|0.267990|0.304390|54–136–159|
|ce-w4-e5-minimal|blend80:20 / maxF1|0.368794|0.729092|104–247–109|
|ce-w4-e5-minimal|blend90:10 / C-budget|0.235589|0.314137|47–139–166|
|ce-w4-e5-minimal|blend90:10 / maxF1|0.304511|0.663318|81–238–132|
|ce-w4-e5-minimal|blend95:5 / C-budget|0.291105|0.324405|54–104–159|
|ce-w4-e5-minimal|blend95:5 / maxF1|0.327416|0.642560|83–211–130|
|ce-w4-e5-minimal|blend95:5 / short-control / C-budget|0.252874|0.318006|55–167–158|
|ce-w4-e5-minimal|blend95:5 / short-control / maxF1|0.351575|0.746949|106–284–107|
|ce-w4-e5-minimal|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e5-minimal|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w4-e5-minimal|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w4-e5-minimal|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w4-e5-minimal|stack-native+DL / C-budget|0.267806|0.284747|47–91–166|
|ce-w4-e5-minimal|stack-native+DL / maxF1|0.365554|0.727679|104–252–109|
|ce-w4-e5-minimal|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w4-e5-minimal|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e5-minimal|stack-token / C-budget|0.278373|0.330878|65–189–148|
|ce-w4-e5-minimal|stack-token / maxF1|0.368330|0.672321|107–261–106|
|ce-w4-e5-minimal|stack-token / short-control / C-budget|0.141230|0.329911|62–603–151|
|ce-w4-e5-minimal|stack-token / short-control / maxF1|0.343150|0.974107|134–434–79|
|ce-w4-e5-goldstyle|DL / C-budget|0.242188|0.357143|62–237–151|
|ce-w4-e5-goldstyle|DL / maxF1|0.340206|0.593080|99–270–114|
|ce-w4-e5-goldstyle|DL / short-control / C-budget|0.103314|0.339881|53–760–160|
|ce-w4-e5-goldstyle|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w4-e5-goldstyle|blend50:50 / C-budget|0.263158|0.337872|60–183–153|
|ce-w4-e5-goldstyle|blend50:50 / maxF1|0.342561|0.730506|99–266–114|
|ce-w4-e5-goldstyle|blend80:20 / C-budget|0.307329|0.355580|65–145–148|
|ce-w4-e5-goldstyle|blend80:20 / maxF1|0.343693|0.695312|94–240–119|
|ce-w4-e5-goldstyle|blend90:10 / C-budget|0.279070|0.327307|54–120–159|
|ce-w4-e5-goldstyle|blend90:10 / maxF1|0.363964|0.715774|101–241–112|
|ce-w4-e5-goldstyle|blend95:5 / C-budget|0.291667|0.335119|56–115–157|
|ce-w4-e5-goldstyle|blend95:5 / maxF1|0.358156|0.728051|101–250–112|
|ce-w4-e5-goldstyle|blend95:5 / short-control / C-budget|0.268793|0.322768|59–167–154|
|ce-w4-e5-goldstyle|blend95:5 / short-control / maxF1|0.350584|0.747619|105–281–108|
|ce-w4-e5-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e5-goldstyle|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w4-e5-goldstyle|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w4-e5-goldstyle|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w4-e5-goldstyle|stack-native+DL / C-budget|0.293103|0.265923|51–84–162|
|ce-w4-e5-goldstyle|stack-native+DL / maxF1|0.329764|0.542708|77–177–136|
|ce-w4-e5-goldstyle|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w4-e5-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e5-goldstyle|stack-token / C-budget|0.272727|0.342634|63–186–150|
|ce-w4-e5-goldstyle|stack-token / maxF1|0.342373|0.685417|101–276–112|
|ce-w4-e5-goldstyle|stack-token / short-control / C-budget|0.118605|0.300670|51–596–162|
|ce-w4-e5-goldstyle|stack-token / short-control / maxF1|0.347938|0.994345|135–428–78|
|ce-w4-e6-minimal|DL / C-budget|0.285714|0.258631|61–153–152|
|ce-w4-e6-minimal|DL / maxF1|0.331588|0.567560|95–265–118|
|ce-w4-e6-minimal|DL / short-control / C-budget|0.141026|0.288095|55–512–158|
|ce-w4-e6-minimal|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w4-e6-minimal|blend50:50 / C-budget|0.261501|0.291890|54–146–159|
|ce-w4-e6-minimal|blend50:50 / maxF1|0.359066|0.694643|100–244–113|
|ce-w4-e6-minimal|blend80:20 / C-budget|0.300000|0.309524|60–127–153|
|ce-w4-e6-minimal|blend80:20 / maxF1|0.361940|0.689360|97–226–116|
|ce-w4-e6-minimal|blend90:10 / C-budget|0.305630|0.294792|57–103–156|
|ce-w4-e6-minimal|blend90:10 / maxF1|0.336634|0.608110|85–207–128|
|ce-w4-e6-minimal|blend95:5 / C-budget|0.302703|0.317634|56–101–157|
|ce-w4-e6-minimal|blend95:5 / maxF1|0.365314|0.719122|99–230–114|
|ce-w4-e6-minimal|blend95:5 / short-control / C-budget|0.301020|0.304315|59–120–154|
|ce-w4-e6-minimal|blend95:5 / short-control / maxF1|0.360424|0.715923|102–251–111|
|ce-w4-e6-minimal|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e6-minimal|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w4-e6-minimal|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w4-e6-minimal|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w4-e6-minimal|stack-native+DL / C-budget|0.320700|0.268155|55–75–158|
|ce-w4-e6-minimal|stack-native+DL / maxF1|0.376271|0.683631|111–266–102|
|ce-w4-e6-minimal|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w4-e6-minimal|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e6-minimal|stack-token / C-budget|0.284444|0.320461|64–173–149|
|ce-w4-e6-minimal|stack-token / maxF1|0.370107|0.660640|104–245–109|
|ce-w4-e6-minimal|stack-token / short-control / C-budget|0.169972|0.322321|60–433–153|
|ce-w4-e6-minimal|stack-token / short-control / maxF1|0.342246|0.921280|128–407–85|
|ce-w4-e6-goldstyle|DL / C-budget|0.242291|0.308929|55–186–158|
|ce-w4-e6-goldstyle|DL / maxF1|0.326333|0.676414|101–305–112|
|ce-w4-e6-goldstyle|DL / short-control / C-budget|0.121495|0.320833|52–591–161|
|ce-w4-e6-goldstyle|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w4-e6-goldstyle|blend50:50 / C-budget|0.270270|0.315848|60–171–153|
|ce-w4-e6-goldstyle|blend50:50 / maxF1|0.355717|0.638095|98–240–115|
|ce-w4-e6-goldstyle|blend80:20 / C-budget|0.243560|0.306176|52–162–161|
|ce-w4-e6-goldstyle|blend80:20 / maxF1|0.360902|0.679613|96–223–117|
|ce-w4-e6-goldstyle|blend90:10 / C-budget|0.273684|0.282664|52–115–161|
|ce-w4-e6-goldstyle|blend90:10 / maxF1|0.313725|0.601935|80–217–133|
|ce-w4-e6-goldstyle|blend95:5 / C-budget|0.280423|0.310119|53–112–160|
|ce-w4-e6-goldstyle|blend95:5 / maxF1|0.321083|0.644792|83–221–130|
|ce-w4-e6-goldstyle|blend95:5 / short-control / C-budget|0.281030|0.323363|60–154–153|
|ce-w4-e6-goldstyle|blend95:5 / short-control / maxF1|0.359322|0.741890|106–271–107|
|ce-w4-e6-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w4-e6-goldstyle|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w4-e6-goldstyle|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w4-e6-goldstyle|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w4-e6-goldstyle|stack-native+DL / C-budget|0.317808|0.340327|58–94–155|
|ce-w4-e6-goldstyle|stack-native+DL / maxF1|0.373002|0.665253|105–245–108|
|ce-w4-e6-goldstyle|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w4-e6-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w4-e6-goldstyle|stack-token / C-budget|0.275395|0.349628|61–169–152|
|ce-w4-e6-goldstyle|stack-token / maxF1|0.365348|0.601786|97–221–116|
|ce-w4-e6-goldstyle|stack-token / short-control / C-budget|0.127660|0.330506|54–579–159|
|ce-w4-e6-goldstyle|stack-token / short-control / maxF1|0.347044|0.978795|135–430–78|
|ce-w2-e6-goldstyle|DL / C-budget|0.262366|0.317411|61–191–152|
|ce-w2-e6-goldstyle|DL / maxF1|0.346760|0.575818|99–259–114|
|ce-w2-e6-goldstyle|DL / short-control / C-budget|0.120401|0.316667|54–630–159|
|ce-w2-e6-goldstyle|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|ce-w2-e6-goldstyle|blend50:50 / C-budget|0.273731|0.337872|62–178–151|
|ce-w2-e6-goldstyle|blend50:50 / maxF1|0.371585|0.671057|102–234–111|
|ce-w2-e6-goldstyle|blend80:20 / C-budget|0.243437|0.311458|51–155–162|
|ce-w2-e6-goldstyle|blend80:20 / maxF1|0.374532|0.678943|100–221–113|
|ce-w2-e6-goldstyle|blend90:10 / C-budget|0.268293|0.304762|55–142–158|
|ce-w2-e6-goldstyle|blend90:10 / maxF1|0.355311|0.695982|97–236–116|
|ce-w2-e6-goldstyle|blend95:5 / C-budget|0.281167|0.309896|53–111–160|
|ce-w2-e6-goldstyle|blend95:5 / maxF1|0.367942|0.718452|101–235–112|
|ce-w2-e6-goldstyle|blend95:5 / short-control / C-budget|0.240964|0.285565|50–152–163|
|ce-w2-e6-goldstyle|blend95:5 / short-control / maxF1|0.362712|0.751711|107–270–106|
|ce-w2-e6-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|ce-w2-e6-goldstyle|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|ce-w2-e6-goldstyle|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|ce-w2-e6-goldstyle|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|ce-w2-e6-goldstyle|stack-native+DL / C-budget|0.354571|0.303869|64–84–149|
|ce-w2-e6-goldstyle|stack-native+DL / maxF1|0.384134|0.558482|92–174–121|
|ce-w2-e6-goldstyle|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|ce-w2-e6-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|ce-w2-e6-goldstyle|stack-token / C-budget|0.285714|0.315848|61–153–152|
|ce-w2-e6-goldstyle|stack-token / maxF1|0.374291|0.600967|99–217–114|
|ce-w2-e6-goldstyle|stack-token / short-control / C-budget|0.136201|0.325967|57–567–156|
|ce-w2-e6-goldstyle|stack-token / short-control / maxF1|0.352480|0.999777|135–418–78|
|focal-w4-e5-goldstyle|DL / C-budget|0.232143|0.280655|52–183–161|
|focal-w4-e5-goldstyle|DL / maxF1|0.326957|0.596131|94–268–119|
|focal-w4-e5-goldstyle|DL / short-control / C-budget|0.063673|0.290030|39–973–174|
|focal-w4-e5-goldstyle|DL / short-control / maxF1|0.353403|1.000000|135–416–78|
|focal-w4-e5-goldstyle|blend50:50 / C-budget|0.271335|0.358929|62–182–151|
|focal-w4-e5-goldstyle|blend50:50 / maxF1|0.352727|0.681994|97–240–116|
|focal-w4-e5-goldstyle|blend80:20 / C-budget|0.278539|0.323810|61–164–152|
|focal-w4-e5-goldstyle|blend80:20 / maxF1|0.309524|0.686682|91–284–122|
|focal-w4-e5-goldstyle|blend90:10 / C-budget|0.263682|0.315699|53–136–160|
|focal-w4-e5-goldstyle|blend90:10 / maxF1|0.326923|0.606176|85–222–128|
|focal-w4-e5-goldstyle|blend95:5 / C-budget|0.284974|0.283110|55–118–158|
|focal-w4-e5-goldstyle|blend95:5 / maxF1|0.311688|0.643155|84–242–129|
|focal-w4-e5-goldstyle|blend95:5 / short-control / C-budget|0.279621|0.312277|59–150–154|
|focal-w4-e5-goldstyle|blend95:5 / short-control / maxF1|0.351759|0.739286|105–279–108|
|focal-w4-e5-goldstyle|lexical-native / C-budget|0.306011|0.319792|56–97–157|
|focal-w4-e5-goldstyle|lexical-native / maxF1|0.352313|0.715848|99–250–114|
|focal-w4-e5-goldstyle|lexical-projection / C-budget|0.303030|0.328869|55–95–158|
|focal-w4-e5-goldstyle|lexical-projection / maxF1|0.357815|0.700595|95–223–118|
|focal-w4-e5-goldstyle|stack-native+DL / C-budget|0.269461|0.263914|45–76–168|
|focal-w4-e5-goldstyle|stack-native+DL / maxF1|0.385356|0.554315|100–206–113|
|focal-w4-e5-goldstyle|stack-native-noDL / C-budget|0.242991|0.260937|39–69–174|
|focal-w4-e5-goldstyle|stack-native-noDL / maxF1|0.369781|0.653720|93–197–120|
|focal-w4-e5-goldstyle|stack-token / C-budget|0.242291|0.316815|55–186–158|
|focal-w4-e5-goldstyle|stack-token / maxF1|0.341030|0.668824|96–254–117|
|focal-w4-e5-goldstyle|stack-token / short-control / C-budget|0.097561|0.329092|48–723–165|
|focal-w4-e5-goldstyle|stack-token / short-control / maxF1|0.336261|0.964360|134–450–79|

Token TP/FP/FN/TN для каждой строки, исходные arm IDs, все fold-counts и ссылки-хэши агрегатов: [JSON чисел](../../data/v7_learning_wave2_results.json). Raw предсказания, C-grid и A-inner-OOF матрицы сохранены в исходных CI-артефактах.

## 3. Правило решения и волна 3

Лучший полный arm: **focal-w4-e5-goldstyle / stack-native+DL / maxF1**, SpanF1 **0.385356**, actual tokenFPR **0.554315**. Ветка: **20k3epochs_best_profile_stronger_stacking**. Старт волны 3 указывается по фактическому run, не по подготовленному коду.
Бывший partial **4/5: .380645/.352118,59–73–119** сменился full **5/5: 0.354571/0.303869,64–84–149**. SpanF1 **снизился на 0.026075**; partial не сохранился.
Фактический wave3 dispatch **[48271491330](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48271491330)**, source `5a4afeb04b9553ed725e47fd10e68b3f59a0d09b`, status на observation **queued**; один запуск,10parallel cap. [Раздельные этапы и ограничения](v7-wave3.md) · [Launch receipt](../../data/v7_learning_wave3_launch.json). Новых quality numbers wave3 пока нет; actual first committed updates подтверждены у 10bases.

Планки неизменны: **>.372** — правило следующей волны; **.45+** — цель; **SpanF1≥.50 при tokenFPR≤.40** — контракт. MaxF1 при повышенном FPR не объявляется выполнением контракта.
