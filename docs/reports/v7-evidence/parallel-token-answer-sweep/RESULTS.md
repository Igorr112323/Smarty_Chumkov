# NEXT wave — token / answer product curves

Original TRAIN FULL5 only:551 pairs/213 gold spans. No new model fit/inference. VAL/held closed.
Original C40 anchors, own-C threshold estimates and pooled TRAIN-OOF development selections are distinct.
Development rows are NOT blind confirmation or a rescue of the primary SpanF1 verdict.

|Profile / scope / objective|Token F1|Token FPR|Token TP/FP/FN/TN|Answer-existence F1|Answer FPR|Answer TP/FP/FN/TN|Objective target met|
|---|---:|---:|---|---:|---:|---|---|
|frozen-TV0-e6 / ORIGINAL C40|0.552562664|0.313318452|4431/4211/2965/9229|0.516129032|0.227528090|96/81/99/275|not selected for new objective|
|frozen-TV0-e6 / honest own-C / pair_existence|0.544584463|0.468005952|5121/6290/2275/7150|0.566893424|0.339887640|125/121/70/235|True|
|frozen-TV0-e6 / honest own-C / token_level|0.549570648|0.348288690|4576/4681/2820/8759|0.525773196|0.255617978|102/91/93/265|True|
|frozen-TV0-e6 / DEVELOPMENT selected / pair_existence|0.536493374|0.517931548|5263/6961/2133/6479|0.571428571|0.393258427|134/140/61/216|True|
|frozen-TV0-e6 / DEVELOPMENT selected / token_level|0.555228362|0.380580357|4808/5115/2588/8325|0.535000000|0.275280899|107/98/88/258|True|
|lexical-native-frozen / ORIGINAL C40|0.508741364|0.373139881|4234/5015/3162/8425|0.530503979|0.230337079|100/82/95/274|not selected for new objective|
|lexical-native-frozen / honest own-C / pair_existence|0.520313966|0.564806548|5270/7591/2126/5849|0.564655172|0.387640449|131/138/64/218|True|
|lexical-native-frozen / honest own-C / token_level|0.468642041|0.307217262|3527/4129/3869/9311|0.469565217|0.193820225|81/69/114/287|False|
|lexical-native-frozen / DEVELOPMENT selected / pair_existence|0.539048452|0.568080357|5546/7635/1850/5805|0.588983051|0.387640449|139/138/56/218|True|
|lexical-native-frozen / DEVELOPMENT selected / token_level|0.512249183|0.398586310|4391/5357/3005/8083|0.549618321|0.252808989|108/90/87/266|True|
|mixed-gbm-base-boundary / ORIGINAL C40|0.509169915|0.317633929|3984/4269/3412/9171|0.494444444|0.213483146|89/76/106/280|not selected for new objective|
|mixed-gbm-base-boundary / honest own-C / pair_existence|0.514886352|0.485193452|4825/6521/2571/6919|0.538461538|0.359550562|119/128/76/228|True|
|mixed-gbm-base-boundary / honest own-C / token_level|0.499115044|0.269940476|3666/3628/3730/9812|0.464705882|0.185393258|79/66/116/290|False|
|mixed-gbm-base-boundary / DEVELOPMENT selected / pair_existence|0.525122050|0.528645833|5163/7105/2233/6335|0.553648069|0.398876404|129/142/66/214|True|
|mixed-gbm-base-boundary / DEVELOPMENT selected / token_level|0.515621330|0.390029762|4390/5242/3006/8198|0.515151515|0.278089888|102/99/93/257|True|
|mixed-gbm-small-base-boundary / ORIGINAL C40|0.493046621|0.364806548|4024/4903/3372/8537|0.509283820|0.241573034|96/86/99/270|not selected for new objective|
|mixed-gbm-small-base-boundary / honest own-C / pair_existence|0.489625620|0.446279762|4342/5998/3054/7442|0.521531100|0.320224719|109/114/86/242|True|
|mixed-gbm-small-base-boundary / honest own-C / token_level|0.494076999|0.357738095|4004/4808/3392/8632|0.508021390|0.235955056|95/84/100/272|False|
|mixed-gbm-small-base-boundary / DEVELOPMENT selected / pair_existence|0.512137823|0.509970238|4905/6854/2491/6586|0.570806100|0.373595506|131/133/64/223|True|
|mixed-gbm-small-base-boundary / DEVELOPMENT selected / token_level|0.483181178|0.370684524|3943/4982/3453/8458|0.519685039|0.244382022|99/87/96/269|False|

Existence on actual measured FULL5 (not a population guarantee):
Honest own-C: {'token_level': True, 'pair_existence': True}
Pooled development-selected: {'token_level': True, 'pair_existence': True}

Exact thresholds per fold, source/decoder/policy/file SHAs, curves CSV/JSON/SVG, raw event matrices and paired conditional bootstrap draws are in this native artifact.
CI are marginal, conditional on fixed selected models/policies; NOT selection corrected or independent blind confirmation.
No threshold retuning on T is substituted for the honest rows. No M1–M8 or primary SpanF1 gate changed.
VAL still requires complete eligible SpanF1>.372 at actual tokenFPR<=.40 AND a new direct user command; held closed.
