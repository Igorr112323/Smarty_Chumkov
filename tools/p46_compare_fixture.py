"""Single value-level diff of two captured public-fixture feature tables."""
import json, math, sys
from pathlib import Path
from spanver import ensemble
assert len(sys.argv)==3
left=json.loads(Path(sys.argv[1]).read_text());right=json.loads(Path(sys.argv[2]).read_text())
ids_left=sorted(left);ids_right=sorted(right)

def flatten(obj,path=()):
    if isinstance(obj,dict):
        out={}
        for key in sorted(obj): out.update(flatten(obj[key],path+(key,)))
        return out
    if isinstance(obj,list):
        out={}
        for i,v in enumerate(obj):out.update(flatten(v,path+(str(i),)))
        if not obj:out[path]=[]
        return out
    return {path:obj}

L=flatten(left);R=flatten(right);keys_left=set(L);keys_right=set(R)
nonnum=[];differences=[];counts_by_pair={};max_abs=0.
for path in sorted(keys_left&keys_right):
    a,b=L[path],R[path]
    if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
        if not math.isfinite(a) or not math.isfinite(b):raise ValueError('nonfinite synthetic input')
        d=abs(a-b)
        if d>0:
            max_abs=max(max_abs,d);differences.append((path,d));counts_by_pair[path[0]]=counts_by_pair.get(path[0],0)+1
    elif a!=b:nonnum.append(path)
features_left=sorted({'.'.join(p[1:]) for p in keys_left});features_right=sorted({'.'.join(p[1:]) for p in keys_right})
same_ids=ids_left==ids_right;same_features=features_left==features_right
out={'scope':'one authored synthetic fixture; full returned feature tables from P43/P44, no held/val',
     'ids_p43':ids_left,'ids_p44':ids_right,'ids_equal':same_ids,'count_p43':len(ids_left),'count_p44':len(ids_right),
     'feature_names':list(ensemble.FEATURE_NAMES),'flattened_feature_paths_equal':same_features,
     'flattened_feature_paths_count_p43':len(features_left),'flattened_feature_paths_count_p44':len(features_right),
     'only_p43_paths':['.'.join(p) for p in sorted(keys_left-keys_right)][:30],
     'only_p44_paths':['.'.join(p) for p in sorted(keys_right-keys_left)][:30],
     'changed_pair_records':len(counts_by_pair),'changed_scalar_count':len(differences),
     'non_numeric_differences':['.'.join(p) for p in nonnum][:20],'max_absolute_delta':max_abs,
     'example_numeric_difference_keys':['.'.join(p) for p,d in sorted(differences,key=lambda x:-x[1])[:12]],
     'within_1e_minus_9':same_ids and same_features and not nonnum and max_abs<1e-9,
     'exact_value_equality':same_ids and same_features and not nonnum and not differences}
# This comparison only assigns A for numerical equality under the user's rule;
# actual readiness/production runner is a separate question.
out['outcome']='A' if out['within_1e_minus_9'] else 'B-or-C-source-not-yet-established'
print('::notice title=P46-Value-Diff::'+json.dumps(out,ensure_ascii=True,separators=(',',':')))
Path('out/p46-diff').mkdir(parents=True,exist_ok=True)
Path('out/p46-diff/value-diff.json').write_text(json.dumps(out,ensure_ascii=True,indent=2)+'\n')
