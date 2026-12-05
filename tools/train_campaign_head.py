"""CI-only controlled refit with new approved-train class/multi-error synthesis.

The original CI matrix/forest is independently reproduced as a same-data
control. Only then add declared synthetic TRAIN rows and fit fresh heads.
Selection uses approved val + declared dev, never blind controls or held.
"""
import argparse
import base64
import copy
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
from spanver import ensemble, fast_features, model_runtime, span_confidence
from spanver.evaluate import iou, metrics
from tools import campaign_augmentation
from tools.campaign_fnfp import Evaluator, class_search, matrices, table_for
from tools.detector_augmentation import generate as original_augmentation
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.select_multispan import diagnostics, observe
from tools.train_model_head import GRID, AUGMENTATION_UNITS, canonical, fit
from tools.training_registry import load_registry

ALPHAS=(.1,.25,.5)


def unique(folder,name):
    found=list(Path(folder).rglob(name))
    if len(found)!=1:raise ValueError('requires one '+name)
    return found[0]


def session_goals(raw):
    s=raw['span_level']
    return s['f1']>=.47 and s['recall']>=.60 and raw['token_level']['fpr']<=.35


def run(a):
    import numpy as np
    import scipy,sklearn,torch
    from threadpoolctl import threadpool_info
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={'provenance':provenance(),'scope':'CI-only fresh augmented task heads, same encoder/5channels; no blind/held',
            'phase':'verify original matrix and same-data fit','all_pass':False,'runtime_promoted':False}
    write_json(out/'augmentation-training.json',report)
    train,val,data=load_registry(a.registry,with_provenance=True)
    current=ensemble.load_head(weights=a.weights)
    raw_cache,source=load_cache(a.feature_cache,data,current['weights_sha256'])
    old_extra,old_manifest=original_augmentation(train,limit=AUGMENTATION_UNITS)
    if source['augmentation']!=old_manifest or set(raw_cache['train'])!={p['pair_id'] for p in train+old_extra}:
        raise ValueError('original augmentation/cache membership differs')
    matrix_path=unique(a.feature_cache,'matrix.json')
    if sha256(matrix_path)!=source['feature_matrix_sha256']:
        raise ValueError('original CI matrix bytes differ')
    matrix=json.loads(matrix_path.read_text())
    # New estimator, same pinned data and parameters, no fitted object loaded.
    _,control_forest=fit(matrix,current['model_parameters'])
    original_repeat=canonical(control_forest)==canonical(current['model'])
    if not original_repeat:raise ValueError('same-data fresh fit does not reproduce original learned forest')
    seed=copy.deepcopy(current)
    if a.policy_candidate:
        selected=json.loads(unique(a.policy_candidate,'fnfp-campaign.json').read_text())
        path=unique(a.policy_candidate,'model_head.json')
        if selected['all_pass'] is not True or sha256(path)!=selected['head_sha256']:
            raise ValueError('policy candidate not bound to a successful complete class campaign')
        seed=json.loads(path.read_text())
        if (seed['model']!=current['model'] or seed['weights_sha256']!=current['weights_sha256']
                or selected['training_data_sha256']!=data['training_data_sha256']):
            raise ValueError('policy-only seed changed learned model/encoder/data')
        report['policy_seed_source']=selected['provenance']
    dev=development();extra,augmentation=campaign_augmentation.generate(train)
    bundle=model_runtime.load_bundle(a.weights);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    raw={p['pair_id']:raw_cache[split][p['pair_id']] for split,pairs in (('train',train),('val',val)) for p in pairs}
    extra_ids={p['pair_id']for p in extra}
    for p in dev+extra:
        table,_=fast_features.feature_table(bundle,p['model_output'],p['document_text'])
        raw[p['pair_id']]=table
        if p['pair_id']in extra_ids:
            for row in table['rows']:
                quality=max((iou(row['start'],row['end'],s['start'],s['end'])for s in p['spans']),default=0.)
                positive=quality>=.5
                matrix['vectors'].append(row['head_vector']);matrix['labels'].append(int(positive));matrix['quality'].append(quality)
                matrix['weights'].append(.35/math.sqrt(max(1,len(table['rows'])))*(4. if positive else 1.))
    write_json(out/'matrix.json',matrix)
    # Same fixed declared dev/val baseline for every new model/alpha cell.
    baseline_tables=table_for(val+dev,raw,seed,seed['policy']['alpha'])
    baseline=Evaluator(val,dev,baseline_tables,seed['policy']).control
    report.update(**data,phase='fresh fits and val/dev-only class selection',
        original_matrix_source=source['provenance'],original_matrix_sha256=source['feature_matrix_sha256'],
        original_same_data_refit_exact=original_repeat,original_same_data_refit_fresh_estimator=True,
        augmentation=augmentation,old_augmentation=old_manifest,
        augmentation_generator_sha256=sha256(ROOT/'tools/campaign_augmentation.py'),
        baseline=baseline,training_pairs_original=len(train)+len(old_extra),additional_training_pairs=len(extra),
        training_candidates=len(matrix['labels']),positive_candidates=sum(matrix['labels']),
        matrix_sha256=sha256(out/'matrix.json'),cells=[],
        dev_sha256={n:sha256(ROOT/'tests/fixtures'/n)for n in ('semantic_dev_v1.json','multierror_dev_v3.json')},
        environment={'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,
            'sklearn':sklearn.__version__,'torch':torch.__version__,'threadpools':threadpool_info(),
            'openblas_coretype':os.environ.get('OPENBLAS_CORETYPE'),'pythonhashseed':os.environ.get('PYTHONHASHSEED')})
    write_json(out/'augmentation-training.json',report)
    flat=[row for p in val for row in raw[p['pair_id']]['rows']]
    x=np.asarray([row['head_vector']for row in flat],dtype=float)
    best=None
    for index,parameters in enumerate(GRID):
        estimator,forest=fit(matrix,parameters)
        model={'model':forest}
        expected=estimator.predict_proba(x)[:,1] if parameters['kind']=='classifier' else np.clip(estimator.predict(x),0.,1.)
        observed=np.asarray([ensemble.model_risk(row['head_vector'],model)for row in flat])
        parity=float(np.max(np.abs(expected-observed)))
        if parity>1e-10:raise ValueError('new head stdlib/sklearn parity failed')
        for alpha in ALPHAS:
            base=copy.deepcopy(seed['policy']);base['alpha']=alpha
            scored=table_for(val+dev,raw,model,alpha)
            policy,selected,selection=class_search(val,dev,scored,base,floor=baseline,exact=False,
                explore_infeasible=True,threshold_passes=2)
            # Complete per-class diagnostics, not just a final winner table.
            # Interval/text detail remains in the final full diagnostic; stages
            # keep ALL type counts and loss reasons without multiplying texts.
            for stage in selection['stages']:
                stage['type_tables']={}
                for group,pairs in (('val',val),('dev',dev)):
                    detail=diagnostics(pairs,raw,scored,stage['policy'])
                    stage['type_tables'][group]={k:detail[k]for k in
                        ('by_gold_type','stages','fp_by_candidate_type')}
            row={'parameters':parameters,'alpha':alpha,'policy':policy,**selected,
                 'selection':selection,'parity_max_abs':parity,'session_quality_goals':session_goals(selected['val'])}
            report['cells'].append(row)
            # Enforce the requested recall/F1 target jointly when an eligible
            # cell exists; otherwise retain the best feasible measured result.
            evaluator=Evaluator(val,dev,scored,base,floor=baseline)
            feasible=evaluator.feasible(selected)
            row['feasible']=feasible
            key=(int(feasible),int(session_goals(selected['val'])))+evaluator.key(selected)[1:]
            if best is None or key>best[0]:best=key,copy.deepcopy(forest),row
            write_json(out/'augmentation-training.json',report)
            print('augmented val',index,alpha,selected['val']['span_level'],
                  'old/multi',selected['dev']['old']['passed'],selected['dev']['multi']['passed'],'feasible',feasible,flush=True)
    _,forest,selected=best
    write_json(out/'selected-parameters.json',selected['parameters'])
    subprocess.run([sys.executable,__file__,'--repeat-matrix',str(out/'matrix.json'),
        '--parameters',str(out/'selected-parameters.json'),'--out',str(out/'repeat')],check=True)
    repeated=json.loads((out/'repeat/model.json').read_text())
    if canonical(repeated)!=canonical(forest):raise ValueError('new augmented head independent process repeat differs')
    head=copy.deepcopy(current);head['model']=forest;head['policy']=selected['policy']
    scored=table_for(train+val+dev,raw,head,selected['alpha'])
    train_obs,train_raw,_=observe(train,scored,selected['policy'])
    val_obs,val_raw,_=observe(val,scored,selected['policy'])
    if matrices(val_raw)!=selected['val']:raise ValueError('full frozen evaluation differs from selected raw counts')
    prior=min(1.-1e-12,max(1e-12,sum(y for _,y in train_obs)/max(1,len(train_obs))))
    head.update(span_calibration=span_confidence.fit(val_obs,prior),training_source=provenance(),
                decoder_selection_source=provenance(),training_data_sha256=data['training_data_sha256'],
                model_parameters=selected['parameters'],augmentation={'original':old_manifest,'expanded':augmentation})
    write_json(out/'model_head.json',head)
    predictor=ensemble.Predictor(a.weights,out/'model_head.json')
    actual=metrics(val,lambda p:predictor(p['model_output'],p['document_text'])['spans'])
    if actual!=val_raw:raise ValueError('actual augmented runtime differs from selected feature tables')
    report.update(phase='completed independent repeat and actual-runtime verification',selected=selected,
        head_sha256=sha256(out/'model_head.json'),independent_repeat_exact_match=True,independent_repeat_process=True,
        val=actual,train=train_raw,diagnostics=diagnostics(val,raw,scored,selected['policy']),
        development_diagnostics=diagnostics(dev,raw,scored,selected['policy']),
        actual_runtime_matches_selection=True,acceptance_read=False,held_read=False,
        candidate_feasible=selected['feasible'],session_quality_goals=session_goals(actual),all_pass=True,
        all_pass_scope='fresh fits, reproducible control/repeat and runtime executed; quality goals and promotion separate')
    write_json(out/'augmentation-training.json',report)
    write_json(out/'model-head-candidate.json',{'provenance':provenance(),'sha256':report['head_sha256'],
        'encoding':'zlib-base64','data':base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode()})
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data');parser.add_argument('--weights',default='models/rubert-tiny2')
    parser.add_argument('--feature-cache');parser.add_argument('--policy-candidate')
    parser.add_argument('--out',default='out/augmentation');parser.add_argument('--repeat-matrix');parser.add_argument('--parameters')
    a=parser.parse_args(argv)
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE')
            or os.environ.get('GITHUB_EVENT_NAME') not in {'workflow_dispatch','pull_request'}):
        parser.error('CI-only approved train refit, no local/protected/blind IO')
    if a.repeat_matrix:
        _,model=fit(json.loads(Path(a.repeat_matrix).read_text()),json.loads(Path(a.parameters).read_text()))
        write_json(Path(a.out)/'model.json',model);return 0
    if not a.feature_cache:parser.error('--feature-cache required for original SHA-bound control')
    try:return run(a)
    except Exception as error:
        import traceback
        path=Path(a.out)/'augmentation-training.json'
        report=json.loads(path.read_text())if path.exists()else{'provenance':provenance()}
        report.update(all_pass=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc()[-8000:])
        write_json(path,report);raise


if __name__=='__main__':raise SystemExit(main())
