"""CI-only clean head/ensemble fit on SHA-approved train/val. Never held/semantic.

Encoder is frozen, offline and bound including tokenizer. Head candidates are
fresh sklearn estimators; selected parameters are refit in an independent
Python process from the same feature matrix. Only val selects ensemble policy.
"""
import argparse
import copy
import hashlib
import json
import math
import os
import platform
from pathlib import Path
import subprocess
import sys
import zlib
import base64

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, model_features, precision, span_confidence
from spanver.evaluate import iou, metrics, match_spans, FORMULAS
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.training_registry import load_registry
from tools.detector_augmentation import generate
from tools.train_detector_ranker import export
from tools.tune_type_thresholds import counts, raw_from_counts, objective
from tools.sweep_detector import compact

GRID = (
    {'kind': 'classifier', 'max_iter': 100, 'max_leaf_nodes': 15, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 25},
    {'kind': 'classifier', 'max_iter': 140, 'max_leaf_nodes': 31, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 25},
    {'kind': 'quality_regression', 'max_iter': 140, 'max_leaf_nodes': 15, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 25},
)
ALPHAS = (0.0, .1, .25, .5, .75)
AUGMENTATION_UNITS = 400


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def fit(matrix, parameters):
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    params = {k:v for k,v in parameters.items() if k != 'kind'}
    kind = parameters['kind']
    cls = HistGradientBoostingClassifier if kind == 'classifier' else HistGradientBoostingRegressor
    model = cls(**params, random_state=0, early_stopping=False)
    target = np.asarray(matrix['quality'] if kind != 'classifier' else matrix['labels'])
    model.fit(np.asarray(matrix['vectors'], dtype=float), target, sample_weight=np.asarray(matrix['weights']))
    forest = export(model)
    forest['n_features'] = len(ensemble.FEATURE_NAMES)
    forest['link'] = 'logit' if kind == 'classifier' else 'identity'
    return model, forest


def policy_search(pairs, tables, alpha):
    """Deterministic coordinate breakpoint search; NOT claimed exhaustive joint.

    Cache only pair predictions' exact frozen-evaluator matrices. Selection
    criteria include tokenFPR <= .35; semantic fixtures are not read here.
    """
    families = ensemble.FAMILIES
    pair_cache = {p['pair_id']: {} for p in pairs}
    ordered = {p['pair_id']: sorted(tables[p['pair_id']]['rows'], key=lambda r:(-r['risk'],r['start'],r['end'])) for p in pairs}
    def evaluate(policy):
        summed = [0]*16
        for pair in pairs:
            pid = pair['pair_id']
            spans = ensemble.decode(dict(tables[pid], rows=ordered[pid]), policy)
            key = tuple((s['start'],s['end']) for s in spans)
            result = pair_cache[pid].get(key)
            if result is None:
                result = counts(metrics([pair], lambda _: spans))
                pair_cache[pid][key] = result
            for i,x in enumerate(result):
                summed[i] += x
        raw = raw_from_counts(summed)
        if raw['token_level']['fpr'] > .35:
            return (-1.,), raw
        return objective(raw), raw
    # Quantile breakpoint cap bounds search time; full selected-point metrics
    # are independently recomputed below. No promise of global optimality.
    grids = {}
    for family in families:
        values = sorted({r['risk'] for t in tables.values() for r in t['rows'] if r['precision_type'] == family})
        observed = values if len(values) <= 32 else [values[round(i*(len(values)-1)/31)] for i in range(32)]
        grids[family] = sorted({0., 1., .3, .5, .7, .9} | {max(0., math.nextafter(v,-math.inf)) for v in observed})
    all_scores = sorted({r['risk'] for t in tables.values() for r in t['rows']})
    global_grid = sorted({0., 1., .3, .5, .7, .9} | set(all_scores[::max(1,len(all_scores)//60)]))
    # Exact joint max1 control retains every eligible type's score breakpoint;
    # a coarse coordinate search must not underperform the committed lexical
    # operating point merely because a quantile missed its narrow interval.
    from tools.tune_type_thresholds import select as exact_max1
    selected, exact_raw, _, _ = exact_max1(pairs, tables, margins=(.01,))
    exact_policy = {'alpha':alpha,'margin':selected['margin'],'thresholds':selected['thresholds'],
                    'gate':.0029193536361599454,'nms_iou':.1,'max_spans':1,'secondary_threshold':1.0}
    best = (objective(exact_raw), exact_policy, exact_raw)
    summaries = [{'policy':exact_policy,'raw':compact(exact_raw),'search':'exact joint max1'}]
    for max_spans, secondary in ((1, 1.0), (2, .7), (2, .85), (2, .95), (3, .85)):
        current = {'alpha': alpha, 'margin': .01, 'thresholds': {f:.29 for f in families},
                   'gate': .0029193536361599454, 'nms_iou': .1, 'max_spans': max_spans, 'secondary_threshold': secondary}
        candidate_best = None
        for cut in global_grid:
            policy = dict(current, thresholds={f:cut-.01 for f in families})
            key,raw = evaluate(policy)
            if candidate_best is None or key > candidate_best[0]:
                candidate_best = key,copy.deepcopy(policy),raw
        key,current,raw = candidate_best
        for _ in range(3):
            changed = False
            for family in families:
                family_best = key,current,raw
                for cut in grids[family]:
                    policy = copy.deepcopy(current)
                    policy['thresholds'][family] = cut-.01
                    pk,pr = evaluate(policy)
                    if pk > family_best[0]:
                        family_best = pk,policy,pr
                if family_best[0] > key:
                    changed = True
                    key,current,raw = family_best
            if not changed:
                break
        summaries.append({'policy':current,'raw':compact(raw)})
        if best is None or key > best[0]:
            best = key,current,raw
    return best, summaries


def observe(pairs, tables, policy):
    results = {p['pair_id']: ensemble.decode(tables[p['pair_id']],policy) for p in pairs}
    raw = metrics(pairs, lambda p:results[p['pair_id']])
    observations = []
    for p in pairs:
        previous = 0
        spans = results[p['pair_id']]
        for i,span in enumerate(spans):
            matched,_,_ = match_spans(spans[:i+1],p.get('spans',[]))
            observations.append((span['risk'],int(matched>previous)))
            previous = matched
    assert sum(y for _,y in observations) == raw['span_level']['tp']
    return observations,raw


def run(args):
    import numpy as np
    import scipy, sklearn, torch
    from threadpoolctl import threadpool_info
    train,val,data = load_registry(args.registry,with_provenance=True)
    extra,augmentation = generate(train,limit=AUGMENTATION_UNITS)
    training = train+extra
    out = Path(args.out)
    bundle = model_features.load_model(args.weights)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    tables = {'train':{},'val':{}}
    matrix = {'vectors':[],'labels':[],'quality':[],'weights':[]}
    source = {name:sha256(ROOT/name) for name in ('spanver/model_features.py','spanver/ensemble.py','spanver/fresh_ranker.py','spanver/claims.py')}
    cache = out/'features.jsonl'
    out.mkdir(parents=True,exist_ok=True)
    if args.feature_cache:
        import ast
        cache_root=Path(args.feature_cache)
        def unique(name):
            paths=list(cache_root.rglob(name))
            if len(paths)!=1:raise ValueError('feature artifact requires exactly one '+name)
            return paths[0]
        original=json.loads(unique('model-head-training.json').read_text())
        if original['training_data_sha256']!=data['training_data_sha256'] or original['encoder_sha256']!=bundle['sha'] or original['augmentation']!=augmentation:
            raise ValueError('cached feature registry/encoder/augmentation mismatch')
        for name in ('spanver/model_features.py','spanver/fresh_ranker.py','spanver/claims.py'):
            if original['feature_source_sha256'][name]!=sha256(ROOT/name):raise ValueError('feature source changed: '+name)
        # Runtime ai_share code can evolve without invalidating extraction.
        # Compare the extraction functions themselves against the verified old
        # source; never accept an arbitrary legacy feature cache by filename.
        source_sha=original['provenance']['sha']
        raw_source=json.loads(subprocess.check_output(['gh','api',f'repos/Igorr112323/Smarty_Chumkov/contents/spanver/ensemble.py?ref={source_sha}']))
        old_source=base64.b64decode(raw_source['content'])
        if hashlib.sha256(old_source).hexdigest()!=original['feature_source_sha256']['spanver/ensemble.py']:
            raise ValueError('cached extraction source SHA mismatch')
        def functions(source):
            return {n.name:ast.dump(n,include_attributes=False)for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name in ('feature_table','token_summary')}
        if functions(old_source)!=functions((ROOT/'spanver/ensemble.py').read_bytes()):raise ValueError('feature extraction functions changed')
        original_cache=unique('features.jsonl');original_matrix=unique('matrix.json')
        if sha256(original_cache)!=original['feature_cache_sha256'] or sha256(original_matrix)!=original['feature_matrix_sha256']:
            raise ValueError('cached feature bytes differ from original CI evidence')
        import shutil
        shutil.copyfile(original_cache,cache)
        matrix=json.loads(original_matrix.read_text())
        for line in cache.read_text().splitlines():
            row=json.loads(line);tables[row['split']][row['pair_id']]=row['table']
        for split,pairs in (('train',training),('val',val)):
            if set(tables[split])!={p['pair_id']for p in pairs}:raise ValueError('feature cache pair membership differs')
        print('Verified feature cache from CI',original['provenance']['run_url'],flush=True)
    else:
        with cache.open('w',encoding='utf-8') as handle:
            for split,pairs in (('train',training),('val',val)):
                for i,p in enumerate(pairs):
                    table,tokens = ensemble.feature_table(bundle,p['model_output'],p['document_text'])
                    tables[split][p['pair_id']] = table
                    handle.write(json.dumps({'pair_id':p['pair_id'],'split':split,'table':table},ensure_ascii=False)+'\n')
                    if split == 'train':
                        synthetic = p.get('source_dataset') == 'approved-train-derived-microclaims'
                        for row in table['rows']:
                            quality = max((iou(row['start'],row['end'],g['start'],g['end']) for g in p.get('spans',[])),default=0.)
                            positive = quality >= .5
                            matrix['vectors'].append(row['head_vector']);matrix['quality'].append(quality);matrix['labels'].append(int(positive))
                            matrix['weights'].append((.35 if synthetic else 1.)/math.sqrt(max(1,len(table['rows'])))*(4. if positive else 1.))
                    if i % 100 == 0:
                        print('features',split,i,'/',len(pairs),'answer_tokens',len(tokens),flush=True)
    write_json(out/'matrix.json',matrix)
    all_cells=[]
    best=None
    for index,parameters in enumerate(GRID):
        print('head fit',index,parameters,flush=True)
        model,forest=fit(matrix,parameters)
        head={'model':forest}
        flat=[r for t in tables['val'].values() for r in t['rows']]
        x=np.asarray([r['head_vector'] for r in flat],dtype=float)
        expected=model.predict_proba(x)[:,1] if parameters['kind']=='classifier' else np.clip(model.predict(x),0.,1.)
        actual=np.asarray([ensemble.model_risk(r['head_vector'],head) for r in flat])
        parity=float(np.max(np.abs(expected-actual)))
        if parity>1e-10:raise ValueError('head export probability/quality parity failed')
        for alpha in ALPHAS:
            scored={p['pair_id']:precision.apply(ensemble.score_table(tables['val'][p['pair_id']],head,alpha),p['model_output'],p['document_text']) for p in val}
            (key,policy,raw),summaries=policy_search(val,scored,alpha)
            print('val cell',index,alpha,raw['span_level'],raw['token_level']['fpr'],flush=True)
            cell={'parameters':parameters,'alpha':alpha,'policy':policy,'val':compact(raw),'parity_max_abs':parity}
            all_cells.append(cell)
            # Prefer a genuine ensemble on an exact metric tie, not a pure-model
            # replacement; alpha0 remains visible as the lexical control.
            order=key+(float(alpha>0),-alpha)
            if best is None or order>best[0]:best=order,copy.deepcopy(head),cell
    _,head,cell=best
    policy=cell['policy']
    selected_model_bytes=canonical(head['model'])
    write_json(out/'selected-parameters.json',cell['parameters'])
    # Independent process, new estimator, no serialized fitted estimator/warm start.
    subprocess.run([sys.executable,__file__,'--repeat-matrix',str(out/'matrix.json'),'--repeat-parameters',str(out/'selected-parameters.json'),'--out',str(out/'repeat')],check=True)
    repeated=json.loads((out/'repeat/model.json').read_text())
    if canonical(repeated)!=selected_model_bytes:raise ValueError('independent head refit differs')
    fitted_tables={split:{p['pair_id']:precision.apply(ensemble.score_table(tables[split][p['pair_id']],head,policy['alpha']),p['model_output'],p['document_text']) for p in pairs} for split,pairs in (('train',train),('val',val))}
    train_obs,train_raw=observe(train,fitted_tables['train'],policy)
    val_obs,val_raw=observe(val,fitted_tables['val'],policy)
    if compact(val_raw)!=cell['val']:raise ValueError('cached selection differs from frozen evaluator')
    prior=sum(y for _,y in train_obs)/max(1,len(train_obs))
    calibration=span_confidence.fit(val_obs,min(1-1e-12,max(1e-12,prior)))
    calibration['scope']='ensemble spans only; not lexical/ai_share'
    head.update(schema=ensemble.SCHEMA,feature_schema_version=model_features.FEATURE_SCHEMA_VERSION,features=list(ensemble.FEATURE_NAMES),
                weights_sha256=bundle['sha'],lexical_sha256=sha256(ROOT/'spanver/ranker_weights.json'),precision_sha256=sha256(ROOT/'spanver/precision_config.json'),
                policy=policy,span_calibration=calibration,training_data_sha256=data['training_data_sha256'],
                approved_data_manifest_sha256=data['approved_data_manifest_sha256'],training_source=provenance(),
                model_parameters=cell['parameters'],augmentation=augmentation)
    write_json(out/'model_head.json',head)
    report={'provenance':provenance(),'scope':'CI train/val ensemble development; not held acceptance',
            'protocol_version':'1.0.0','formulas':FORMULAS,**data,'source_sha256':source_manifest(),'feature_source_sha256':source,
            'augmentation':augmentation,'head_features':list(ensemble.FEATURE_NAMES),'encoder_sha256':bundle['sha'],
            'independent_repeat_exact_match':True,'independent_repeat_process':True,'head_sha256':sha256(out/'model_head.json'),
            'feature_matrix_sha256':sha256(out/'matrix.json'),'feature_cache_sha256':sha256(cache),
            'parameters':cell['parameters'],'policy':policy,'val':val_raw,'train':train_raw,'selection_cells':all_cells,
            'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__,'torch':torch.__version__,
                           'openblas_coretype':os.environ.get('OPENBLAS_CORETYPE'),'threadpools':threadpool_info()},
            'acceptance_or_held_used_for_training_or_selection':False,'all_pass':True}
    write_json(out/'model-head-training.json',report)
    compressed=base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode('ascii')
    write_json(out/'model-head-candidate.json',{'provenance':provenance(),'sha256':sha256(out/'model_head.json'),'encoding':'zlib-base64','data':compressed})
    print(json.dumps({'head_sha256':report['head_sha256'],'val':compact(val_raw),'policy':policy},indent=2),flush=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data');parser.add_argument('--weights',default='models/rubert-tiny2');parser.add_argument('--out',default='out/model-head')
    parser.add_argument('--feature-cache');parser.add_argument('--repeat-matrix');parser.add_argument('--repeat-parameters')
    args=parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME') not in {'pull_request','workflow_dispatch'} or os.environ.get('SPANVER_ACCEPTANCE'):
        parser.error('head training is CI-only, train/val only; never local or held context')
    if args.repeat_matrix:
        matrix=json.loads(Path(args.repeat_matrix).read_text());parameters=json.loads(Path(args.repeat_parameters).read_text())
        _,forest=fit(matrix,parameters);write_json(Path(args.out)/'model.json',forest);return 0
    try:
        run(args)
    except Exception as error:
        import traceback
        failure = {'provenance': provenance(), 'all_pass': False, 'phase': 'head fit/selection',
                   'error_type': type(error).__name__, 'error': str(error), 'traceback': traceback.format_exc()[-10000:]}
        write_json(Path(args.out)/'model-head-training.json', failure)
        print('::error::' + (type(error).__name__ + ': ' + str(error)).replace('%','%25').replace('\n','%0A'))
        raise
    return 0


if __name__=='__main__':
    raise SystemExit(main())
