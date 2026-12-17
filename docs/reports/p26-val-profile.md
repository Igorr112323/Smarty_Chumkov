# P26 VAL profile — pre-VAL C rule

From saved [P25 own-C](p25-c-selection.json), choose pooled micro span F1 maximum under pooled tokenFPR ≤ .38 over the common-threshold grid 0 to 1 by .05 plus off; tie lower FPR then higher threshold. No T or VAL values were used. Source SHA256 `af8fb0cb69c3985480ab0ba0ef02395dbe2015ba12e2945a7e7aa42839195ffb`.

**t* = .65**. Own-C span **73/107/140**, token **4398/4920/2998/8520**, F1 **0.371501272**, tokenFPR **0.366071429**. Apply threshold >=.65 to existing GBM+small decoder only when frozen emits no span; otherwise retain frozen. Off competed but did not win. Selected threshold is not the P25 fold-specific policy vector.

[Machine-readable profile](p26-val-profile.json). Full model/decoder and VAL source binding requires a separate pre-access source audit: a common threshold alone does not identify a single model or frozen decoder. Do not read VAL or infer a model arbitrarily. VAL was previously reused (historical .44 is not a fresh result), and held remains closed.
