"""Recalculate P34 aggregates from two saved CI matrices only; never open datasets."""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [('p25-full5.json','TRAIN'),('p26-val-result.json','reused VAL aggregate only')]
def f1(tp,fp,fn): return 2*tp/(2*tp+fp+fn)
def main():
    arms={}
    for filename,scope in SOURCES:
        obj=json.loads((ROOT/'docs/reports'/filename).read_text())
        for name,item in obj['pooled'].items():
            sums=[sum(f['arms'][name]['counts'][i] for f in obj['folds']) for i in range(7)]
            pair=[sum(f['arms'][name]['pair_counts'][i] for f in obj['folds']) for i in range(4)]
            assert sums==item['counts'] and pair==item['pair_counts'], (filename,name)
            assert abs(f1(*sums[:3])-item['span_f1']) < 1e-14
            assert abs(sums[4]/(sums[4]+sums[6])-item['token_fpr']) < 1e-14
            arms[filename+':'+name]={'counts':sums,'pair_counts':pair,'fold_sums_match_pooled':True,'span_f1':f1(*sums[:3]),'token_fpr':sums[4]/(sums[4]+sums[6]),'scope':scope}
    frozen=arms['p25-full5.json:frozen-TV0-e6']['counts']; p25=arms['p25-full5.json:conservative']['counts']
    def check(value, expected, digits):
        rounded=str(Decimal(str(value)).quantize(Decimal('1').scaleb(-digits),rounding=ROUND_HALF_UP))
        return {'full_precision':value,'displayed':rounded,'expected':expected,'exact_at_displayed_precision':rounded==expected}
    checks={'token_F1_0.5526':check(f1(*frozen[3:6]),'0.5526',4), 'span_F1_0.36923':check(f1(*frozen[:3]),'0.36923',5), 'P25_span_F1_0.375':check(f1(*p25[:3]),'0.375',3)}
    assert all(x['exact_at_displayed_precision'] for x in checks.values())
    out={'method':'sum saved CI fold matrices, compare pooled; no dataset IO, fit, inference or new quality wave','sources':[x[0] for x in SOURCES],'arms':arms,'checks':checks}
    (ROOT/'docs/reports/p34-matrix-reproduction.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(checks,indent=2))
if __name__ == '__main__': main()
