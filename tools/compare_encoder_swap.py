"""Actual CI replacement-encoder experiment, never local or protected fitting.

Same approved data/augmentation/five-token features; fresh heads, independent
process repeat. Selection reads only val + declared dev. Semantic is opened
ONLY after all head/policy candidates are frozen, and never selects a cell.
"""
import argparse
import base64
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import zlib
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, fast_features, model_features, multispan, precision, quantized_encoder, span_confidence
from spanver.evaluate import metrics, iou
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.detector_augmentation import generate
from tools.model_feature_cache import load as load_cache
from tools.train_model_head import GRID, AUGMENTATION_UNITS, fit, canonical, observe
from tools.select_multierror import development, search
from tools.sweep_detector import compact

ALPHAS=(.1,.25,.5)


def scored(pairs,tables,head,alpha):
    return {p['pair_id']:multispan.with_units(precision.apply(ensemble.score_table(tables[p['pair_id']],head,alpha),p['model_output'],p['document_text']),p['model_output'])for p in pairs}


def raw(pairs,tables,policy):
    return metrics(pairs,lambda p:ensemble.decode(tables[p['pair_id']],policy))


def dev_summary(dev,tables,policy):
    result={}
    for group in ('old','multi'):
        pairs=[p for p in dev if p['dev_group']==group]
        predictions={p['pair_id']:ensemble.decode(tables[p['pair_id']],policy)for p in pairs}
        passed=0
        for p in pairs:
            m=metrics([p],lambda p:predictions[p['pair_id']])['span_level']
            passed+=m['fp']==m['fn']==0
        result[group]={'passed':passed,'total':len(pairs),'raw':metrics(pairs,lambda p:predictions[p['pair_id']])}
    return result


def benchmark(weights,head,out):
    subprocess.run([sys.executable,str(ROOT/'tools/benchmark_protocol.py'),'--backend','model','--weights',str(weights),
                    '--head',str(head),'--output',str(out)],check=True)
    return json.loads(Path(out).read_text())


def aggregate_semantic(predictor):
    # Post-freeze control only. Do not serialize failed-case identities here.
    from tools.evaluate_ensemble import semantic
    value=semantic(predictor,ROOT/'tests/fixtures/semantic_acceptance.json')
    return {k:v for k,v in value.items()if k!='cases'}


def run(a):
    import numpy as np
    import scipy,sklearn,torch
    from threadpoolctl import threadpool_info
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={'provenance':provenance(),'scope':'Actual CI replacement encoder + head comparison, not held/full-product acceptance',
            'all_pass':False,'phase':'verify pinned encoder source'}
    write_json(out/'encoder-comparison.json',report)
    prov=json.loads((Path(a.provision)/'encoder-provision.json').read_text())
    weights=Path(a.provision)/'bundle'
    if (prov.get('all_pass')is not True or prov['weights_sha256']!=model_features.weights_sha(weights)
            or prov['bundle_bytes']>530_000_000):raise ValueError('unverified encoder artifact or budget')
    for name,digest in prov['files_sha256'].items():
        if sha256(weights/name)!=digest:raise ValueError('encoder artifact file changed: '+name)
    train,val,data=load_registry(a.registry,with_provenance=True)
    extra,augmentation=generate(train,limit=AUGMENTATION_UNITS);training=train+extra;dev=development()
    baseline=ensemble.load_head(weights=a.baseline_weights)
    old_cache,cache_report=load_cache(a.baseline_cache,data,baseline['weights_sha256'])
    if cache_report['augmentation']!=augmentation or set(old_cache['train'])!={p['pair_id']for p in training}:
        raise ValueError('comparison data/augmentation differs from original fit')
    report.update(**data,encoder_source=prov,base_head_sha256=sha256(ensemble.DEFAULT_HEAD),augmentation=augmentation,
                  dev_files_sha256={n:sha256(ROOT/'tests/fixtures'/n)for n in ('semantic_dev_v1.json','multierror_dev_v3.json')})
    write_json(out/'encoder-comparison.json',report)
    old_bundle=model_features.load_model(a.baseline_weights);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    old_raw={p['pair_id']:old_cache[split][p['pair_id']]for split,pairs in (('train',train),('val',val))for p in pairs}
    for p in dev:old_raw[p['pair_id']]=fast_features.feature_table(old_bundle,p['model_output'],p['document_text'])[0]
    old_tables=scored(val+dev,old_raw,baseline,baseline['policy']['alpha'])
    current_val=raw(val,old_tables,baseline['policy'])
    if compact(current_val)!=compact(json.loads((ROOT/'data/model_head_evidence.json').read_text())['val']):
        raise ValueError('baseline no longer matches the delivered CI evidence')
    # Matched-decoder control: both encoders use identical fixed v4 structure
    # and the SAME val-priority cut/extra-strength search, not max1 vs multispan.
    (_,control_policy,control_val,control_dev),control_search=search(val,dev,old_tables,baseline['policy'],priority='val',thorough=False)
    control_head=copy.deepcopy(baseline);control_head['policy']=control_policy
    write_json(out/'control-v4-head.json',control_head)
    report.update(phase='extract same five token features for replacement encoder',controls={
        'delivered':{'policy':baseline['policy'],'val':current_val,'dev':dev_summary(dev,old_tables,baseline['policy'])},
        'matched_v4':{'policy':control_policy,'val':control_val,'dev':dev_summary(dev,old_tables,control_policy),'search':control_search}})
    write_json(out/'encoder-comparison.json',report)
    bundle=quantized_encoder.load(weights);torch.set_num_threads(1)
    tables={};matrix={'vectors':[],'labels':[],'quality':[],'weights':[]}
    exact=hashlib.sha256();exact_rows=exact_tokens=0
    with (out/'features.jsonl').open('w',encoding='utf-8')as handle:
        for split,pairs in (('train',training),('val',val),('dev',dev)):
            for index,p in enumerate(pairs):
                table,token_rows=fast_features.feature_table(bundle,p['model_output'],p['document_text'])
                tables[p['pair_id']]=table
                handle.write(json.dumps({'split':split,'pair_id':p['pair_id'],'table':table},ensure_ascii=False)+'\n')
                if split=='val':
                    reference=ensemble.feature_table(bundle,p['model_output'],p['document_text'])
                    if canonical(reference)!=canonical((table,token_rows)):raise ValueError('replacement fast/reference token/candidate features differ')
                    exact.update(p['pair_id'].encode()+canonical(reference));exact_rows+=len(table['rows']);exact_tokens+=len(token_rows)
                if split=='train':
                    synthetic=p.get('source_dataset')=='approved-train-derived-microclaims'
                    for row in table['rows']:
                        quality=max((iou(row['start'],row['end'],g['start'],g['end'])for g in p.get('spans',[])),default=0.)
                        positive=quality>=.5
                        matrix['vectors'].append(row['head_vector']);matrix['labels'].append(int(positive));matrix['quality'].append(quality)
                        matrix['weights'].append((.35 if synthetic else 1.)/math.sqrt(max(1,len(table['rows'])))*(4. if positive else 1.))
                if index%100==0:print('replacement features',split,index,'/',len(pairs),flush=True)
    write_json(out/'matrix.json',matrix)
    report.update(phase='fresh head fits and val/dev-only selection',training_candidates=len(matrix['labels']),
                  positive_candidates=sum(matrix['labels']),feature_exact_all_val=True,
                  feature_stream_sha256=exact.hexdigest(),val_tokens=exact_tokens,val_candidates=exact_rows)
    write_json(out/'encoder-comparison.json',report)
    cells=[];best=None
    for number,parameters in enumerate(GRID):
        print('FRESH replacement head fit',number,parameters,flush=True)
        estimator,forest=fit(matrix,parameters);head={'model':forest}
        flat=[r for p in val for r in tables[p['pair_id']]['rows']]
        x=np.asarray([r['head_vector']for r in flat],dtype=float)
        expected=estimator.predict_proba(x)[:,1] if parameters['kind']=='classifier' else np.clip(estimator.predict(x),0.,1.)
        parity=float(np.max(np.abs(expected-np.asarray([ensemble.model_risk(r['head_vector'],head)for r in flat]))))
        if parity>1e-10:raise ValueError('replacement head stdlib/sklearn parity failed')
        for alpha in ALPHAS:
            candidate_tables=scored(val+dev,tables,head,alpha)
            base=copy.deepcopy(control_policy);base['alpha']=alpha
            (key,policy,vraw,d),selection=search(val,dev,candidate_tables,base,priority='val',thorough=False,floor=control_val)
            cell={'parameters':parameters,'alpha':alpha,'policy':policy,'val':vraw,'dev':d,'parity_max_abs':parity,
                  'feasible':bool(key[0]),'selection':selection}
            cells.append(cell)
            print('replacement val',number,alpha,vraw['span_level'],d,flush=True)
            if best is None or key>best[0]:best=key,copy.deepcopy(head),cell
    _,head,cell=best
    write_json(out/'selected-parameters.json',cell['parameters'])
    subprocess.run([sys.executable,__file__,'--repeat-matrix',str(out/'matrix.json'),'--parameters',str(out/'selected-parameters.json'),
                    '--out',str(out/'repeat')],check=True)
    repeated=json.loads((out/'repeat/model.json').read_text())
    if canonical(repeated)!=canonical(head['model']):raise ValueError('independent replacement-head fit differs')
    policy=cell['policy'];selected_tables=scored(train+val,tables,head,policy['alpha'])
    train_obs,train_raw=observe(train,selected_tables,policy);val_obs,val_raw=observe(val,selected_tables,policy)
    if compact(val_raw)!=compact(cell['val']):raise ValueError('selected replacement val differs on full recheck')
    prior=min(1-1e-12,max(1e-12,sum(y for _,y in train_obs)/max(1,len(train_obs))))
    calibration=span_confidence.fit(val_obs,prior);calibration['scope']='replacement ensemble spans only, not ai_share'
    head.update(schema=ensemble.SCHEMA,feature_schema_version=model_features.FEATURE_SCHEMA_VERSION,features=list(ensemble.FEATURE_NAMES),
                weights_sha256=bundle['sha'],lexical_sha256=sha256(ROOT/'spanver/ranker_weights.json'),precision_sha256=sha256(ROOT/'spanver/precision_config.json'),
                policy=policy,span_calibration=calibration,training_data_sha256=data['training_data_sha256'],
                approved_data_manifest_sha256=data['approved_data_manifest_sha256'],training_source=provenance(),
                model_parameters=cell['parameters'],augmentation=augmentation)
    write_json(out/'model_head.json',head)
    head_path=out/'model_head.json'
    # This write is the immutable selection freeze BEFORE all semantic reads.
    report.update(phase='frozen before post-selection controls',selection_cells=cells,selected=cell,
                  head_sha256=sha256(head_path),independent_repeat_exact_match=True,independent_repeat_process=True,
                  frozen_before_semantic=True,environment={'python':sys.version,'platform':platform.platform(),
                  'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__,'torch':torch.__version__,
                  'openblas_coretype':os.environ.get('OPENBLAS_CORETYPE'),'threadpools':threadpool_info()})
    write_json(out/'encoder-comparison.json',report)
    new_predictor=ensemble.Predictor(weights,head_path)
    actual_val=metrics(val,lambda p:new_predictor(p['model_output'],p['document_text'])['spans'])
    if compact(actual_val)!=compact(val_raw):raise ValueError('actual replacement runtime differs from selected feature tables')
    current_predictor=ensemble.Predictor(a.baseline_weights)
    matched_predictor=ensemble.Predictor(a.baseline_weights,out/'control-v4-head.json')
    # No model/threshold changes after these post-freeze measurements.
    semantic={name:aggregate_semantic(predictor) for name,predictor in
              (('delivered',current_predictor),('matched_v4',matched_predictor),('replacement',new_predictor))}
    old_bench=benchmark(a.baseline_weights,ensemble.DEFAULT_HEAD,out/'baseline-speed/bench.json')
    new_bench=benchmark(weights,head_path,out/'replacement-speed/bench.json')
    long_names={'answer-50000','answer-2000000','document-2000000-short-answer','document-2000000-answer-2000000'}
    old_speed={r['scenario']:r for r in old_bench['scenarios']};new_speed={r['scenario']:r for r in new_bench['scenarios']}
    speed_checks={'new_frozen_long_pass':all(new_speed[n].get('passed')is True for n in long_names),
                  'new_session_long_pass':all(new_speed[n].get('session_passed')is True for n in long_names),
                  'no_warm_slowdown':all(new_speed[n].get('status')=='measured' and old_speed[n].get('status')=='measured'
                                        and new_speed[n]['max_seconds']<=old_speed[n]['max_seconds']for n in old_speed),
                  'new_1k_session_pass':new_speed['answer-1000'].get('session_passed')is True,
                  'new_cold50k_le_1':new_speed['answer-50000'].get('cold_seconds',float('inf'))<=1.}
    quality_checks={'gain_ge_002_vs_best_old_control':val_raw['span_level']['f1']>=max(current_val['span_level']['f1'],control_val['span_level']['f1'])+.02,
                    'token_fpr_le_035':val_raw['token_level']['fpr']<=.35,
                    'semantic_no_regression':semantic['replacement']['clean_passed']>=semantic['delivered']['clean_passed'] and
                       semantic['replacement']['errors_caught']>=max(semantic['delivered']['errors_caught'],semantic['matched_v4']['errors_caught'])}
    checks={**quality_checks,**speed_checks,'selected_dev_feasible':bool(cell['feasible']),
            'upstream_license_metadata_present':bool(prov.get('license_metadata'))}
    report.update(phase='completed measured comparison',val=actual_val,train=train_raw,semantic=semantic,
                  benchmarks={'delivered':old_bench,'replacement':new_bench},integration_checks=checks,promotable=all(checks.values()),
                  actual_runtime_matches_selection=True,all_pass=True,
                  all_pass_scope='mechanical experiment/repeat/runtime execution ONLY, not quality/speed/promotion',
                  session_targets={'span_f1_ge_047':actual_val['span_level']['f1']>=.47,'semantic32':semantic['replacement']['passed']==32})
    write_json(out/'encoder-comparison.json',report)
    write_json(out/'encoder-passport.json',{'provenance':provenance(),'scope':'replacement encoder experimental candidate, not accepted/published product',
                  'source_model':prov['source_model'],'source_revision':prov['source_revision'],'license_metadata':prov.get('license_metadata'),
                  'bundle_source':prov['provenance'],'weights_sha256':prov['weights_sha256'],'files_sha256':prov['files_sha256'],
                  'weights_bytes':prov['weights_bytes'],'bundle_bytes':prov['bundle_bytes'],'head_sha256':sha256(head_path),
                  'training_data_sha256':data['training_data_sha256'],'feature_schema_version':model_features.FEATURE_SCHEMA_VERSION,
                  'independent_fit_exact':True,'actual_runtime_matches_selection':True,'integration_checks':checks,'promotable':all(checks.values())})
    write_json(out/'model-head-candidate.json',{'provenance':provenance(),'sha256':sha256(head_path),'encoding':'zlib-base64',
                 'data':base64.b64encode(zlib.compress(head_path.read_bytes(),9)).decode()})
    print('COMPLETED replacement comparison',actual_val['span_level'],checks,flush=True)
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--registry',default='out/data')
    p.add_argument('--provision');p.add_argument('--baseline-cache');p.add_argument('--baseline-weights',default='models/rubert-tiny2')
    p.add_argument('--out',default='out/encoder-comparison');p.add_argument('--repeat-matrix');p.add_argument('--parameters');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):p.error('CI-only fitting, never local/held context')
    if a.repeat_matrix:
        _,forest=fit(json.loads(Path(a.repeat_matrix).read_text()),json.loads(Path(a.parameters).read_text()))
        write_json(Path(a.out)/'model.json',forest);return 0
    try:return run(a)
    except Exception as error:
        import traceback
        path=Path(a.out)/'encoder-comparison.json'
        report=json.loads(path.read_text())if path.exists()else{'provenance':provenance()}
        report.update(all_pass=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc()[-8000:])
        write_json(path,report);raise


if __name__=='__main__':raise SystemExit(main())
