"""CI-only re-evaluation of every recoverable rejected clean-lineage model.

Never opens blind fixtures or held. Archived matrices/cache are bound to their
original receipts; forests are freshly reproduced, not retuned in training.
Only operating points change. Old contaminated historical fits are excluded.
"""
import argparse
import base64
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import zlib
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import encoder_adapter, ensemble, fast_features, model_runtime, multispan
from spanver.evaluate import iou, metrics
from tools.campaign_fnfp import matrices, table_for
from tools.detector_augmentation import generate
from tools.model_feature_cache import load as load_cache
from tools.operating_point import budget_key, search
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.select_multispan import diagnostics
from tools.train_model_head import GRID, AUGMENTATION_UNITS, canonical, fit
from tools.training_registry import load_registry

ALPHAS=(.1,.25,.5,.75)


def unique(folder,name):
    paths=list(Path(folder).rglob(name))
    if len(paths)!=1:raise ValueError('requires one archived '+name)
    return paths[0]


def digest(value):return hashlib.sha256(canonical(value)).hexdigest()


def run(a):
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={'provenance':provenance(),'group':a.group,'grid_index':a.index,
            'scope':'free val operating points; no inherited F1/dev floor, no blind/held',
            'phase':'verify archive and approved data','all_pass':False,'runtime_promoted':False,'cells':[]}
    write_json(out/'head-reassessment.json',report)
    train,val,data=load_registry(a.registry,with_provenance=True)
    current=ensemble.load_head(weights=a.weights)
    cached,original=load_cache(a.feature_cache,data,current['weights_sha256'])
    dev=development();bundle=model_runtime.load_bundle(a.weights)
    bundle['torch'].set_num_threads(1);bundle['torch'].use_deterministic_algorithms(True)
    raw={p['pair_id']:cached[split][p['pair_id']]for split,pairs in (('train',train),('val',val))for p in pairs}
    for p in dev:raw[p['pair_id']]=fast_features.feature_table(bundle,p['model_output'],p['document_text'])[0]
    report.update(**data,archive_source=original['provenance'],old_floor_applied=False,
                  dev_used_for_selection=False,baseline_head_sha256=sha256(ensemble.DEFAULT_HEAD))
    head=copy.deepcopy(current);risks=None
    if a.group.startswith('adapter'):
        source=json.loads(unique(a.archive,'adapter-training.json').read_text())
        path=unique(a.archive,'encoder_adapter.json');adapter=json.loads(path.read_text())
        if sha256(path)!=source['adapter_sha256'] or source['training_data_sha256']!=data['training_data_sha256']:
            raise ValueError('archived adapter identity/data mismatch')
        vectors_path=unique(a.archive,'evaluation-vectors.jsonl')
        if sha256(vectors_path)!=source['evaluation_vectors_sha256']:raise ValueError('adapter vectors SHA differs')
        encoded={}
        for line in vectors_path.read_text().splitlines():
            r=json.loads(line);encoded.setdefault(r['pair_id'],{})[(r['start'],r['end'])]=r['vector']
        for p in dev:
            pieces,stems=__import__('spanver.model_features',fromlist=['index_chunks']).index_chunks(p['document_text'])
            vectors={};encoded[p['pair_id']]={}
            for row in raw[p['pair_id']]['rows']:
                fragment=p['model_output'][row['start']:row['end']+1]
                if fragment not in vectors:vectors[fragment]=encoder_adapter.representation(bundle,fragment,pieces,stems)
                encoded[p['pair_id']][(row['start'],row['end'])]=vectors[fragment]
        risks={p['pair_id']:{key:encoder_adapter.probability(v,adapter)for key,v in encoded[p['pair_id']].items()}for p in val+dev}
        learned={k:adapter[k]for k in ('schema','input_width','mean','scale','layers')}
        report.update(archive_source=source['provenance'],learned_model_sha256=digest(learned),
                      archive_matrix_sha256=source['train_matrix_sha256'],original_training_candidates=source['training_candidates'],
                      independent_repeat_exact_match=source['independent_repeat_exact_match'],
                      independent_repeat_scope='original two-process archived adapter receipt; no new adapter fitting')
        blends=(0.,.1,.25,.5)
    else:
        parameters=GRID[a.index]
        if a.group in ('original','lexical'):
            source=original;matrix_path=unique(a.feature_cache,'matrix.json')
            expected=original['feature_matrix_sha256'];archived_head=current
        elif a.group=='augmented':
            source=json.loads(unique(a.archive,'augmentation-training.json').read_text())
            matrix_path=unique(a.archive,'matrix.json');expected=source['matrix_sha256']
            archived_head=json.loads(unique(a.archive,'model_head.json').read_text())
        else:
            source=json.loads(unique(a.archive,'encoder-comparison.json').read_text())
            matrix_path=unique(a.archive,'matrix.json');expected=sha256(matrix_path)
            archived_head=json.loads(unique(a.archive,'model_head.json').read_text())
            replacement={}
            for line in unique(a.archive,'features.jsonl').read_text().splitlines():
                r=json.loads(line);replacement[r['pair_id']]=r['table']
            extra,manifest=generate(train,limit=AUGMENTATION_UNITS)
            if manifest!=source['augmentation']:raise ValueError('177M augmentation recipe differs')
            expected_matrix={'vectors':[],'labels':[],'quality':[],'weights':[]}
            for p in train+extra:
                synthetic=p.get('source_dataset')=='approved-train-derived-microclaims'
                for row in replacement[p['pair_id']]['rows']:
                    quality=max((iou(row['start'],row['end'],g['start'],g['end'])for g in p['spans']),default=0.)
                    positive=quality>=.5
                    expected_matrix['vectors'].append(row['head_vector']);expected_matrix['quality'].append(quality)
                    expected_matrix['labels'].append(int(positive))
                    expected_matrix['weights'].append((.35 if synthetic else 1.)/math.sqrt(max(1,len(replacement[p['pair_id']]['rows'])))*(4. if positive else 1.))
            if digest(expected_matrix)!=digest(json.loads(matrix_path.read_text())):
                raise ValueError('177M archive matrix not reproducible from approved train/cache recipe')
            raw.update(replacement)
        if source['training_data_sha256']!=data['training_data_sha256'] or sha256(matrix_path)!=expected:
            raise ValueError('matrix/data differs from original CI archive')
        matrix=json.loads(matrix_path.read_text());estimator,forest=fit(matrix,parameters)
        if parameters==archived_head['model_parameters'] and canonical(forest)!=canonical(archived_head['model']):
            raise ValueError('fresh fit does not reproduce archived selected forest')
        write_json(out/'parameters.json',parameters)
        subprocess.run([sys.executable,str(ROOT/'tools/train_model_head.py'),'--repeat-matrix',str(matrix_path),
                        '--repeat-parameters',str(out/'parameters.json'),'--out',str(out/'repeat')],check=True)
        if canonical(forest)!=canonical(json.loads((out/'repeat/model.json').read_text())):
            raise ValueError('independent forest repeat differs')
        import numpy as np
        flat=[r for p in val for r in raw[p['pair_id']]['rows']]
        x=np.asarray([r['head_vector']for r in flat],dtype=float)
        expected_risk=estimator.predict_proba(x)[:,1] if parameters['kind']=='classifier' else np.clip(estimator.predict(x),0.,1.)
        parity=float(np.max(np.abs(expected_risk-np.asarray([ensemble.model_risk(r['head_vector'],{'model':forest})for r in flat]))))
        if parity>1e-10:raise ValueError('export parity differs')
        head.update(model=forest,model_parameters=parameters,weights_sha256=archived_head['weights_sha256'])
        report.update(archive_source=source['provenance'],archive_matrix_sha256=expected,
                      learned_model_sha256=digest(forest),parameters=parameters,parity_max_abs=parity,
                      independent_repeat_exact_match=True,independent_repeat_process=True)
        blends=(0.,) if a.group=='lexical' else ALPHAS
    baseline_tables=table_for(val+dev,raw,current,current['policy']['alpha']) if a.group!='base177' else None
    best=None
    for blend in blends:
        base=copy.deepcopy(multispan.lexical_config()['policy'] if a.group=='lexical' else current['policy'])
        if risks is None:
            base['alpha']=blend;scored=table_for(val+dev,raw,head,blend)
        else:
            scored={pid:dict(t,rows=[dict(r,risk=(1.-blend)*r['risk']+blend*risks[pid][(r['start'],r['end'])])
                                     for r in t['rows']])for pid,t in baseline_tables.items()}
        policy,result,selection=search(val,dev,scored,base)
        points=selection.pop('observed_curve');pointfile=out/('curve-'+str(blend)+'.jsonl')
        pointfile.write_text(''.join(json.dumps(p,separators=(',',':'))+'\n'for p in points))
        full=metrics(val,lambda p:ensemble.decode(scored[p['pair_id']],policy))
        if matrices(full)!=result['val']:raise ValueError('full evaluator differs from selection')
        detail=diagnostics(val,raw,scored,policy)
        row={'blend':blend,'policy':policy,'val':full,'dev':result['dev'],'selection':selection,
             'observed_curve_sha256':sha256(pointfile),'observed_curve_file':pointfile.name,
             'type_tables':{k:detail[k]for k in ('by_gold_type','stages','fp_by_candidate_type')}}
        report['cells'].append(row)
        if best is None or budget_key(result)>budget_key(best[0]):best=result,row,scored
        report.update(phase='free operating-point search',selected=best[1])
        write_json(out/'head-reassessment.json',report)
        print('FREE HEAD',a.group,a.index,'blend',blend,full['span_level'],'FPR',full['token_level']['fpr'],flush=True)
    selected=best[1]
    if risks is None and a.group in ('original','augmented'):
        head.update(policy=selected['policy'],training_source=provenance(),decoder_selection_source=provenance())
        head.pop('span_calibration',None)
        write_json(out/'model_head.json',head)
        predictor=ensemble.Predictor(a.weights,out/'model_head.json')
        actual=metrics(val,lambda p:predictor(p['model_output'],p['document_text'])['spans'])
        if actual!=selected['val']:raise ValueError('actual free-head runtime differs')
        report['actual_runtime_matches_selection']=True
        write_json(out/'model-head-candidate.json',{'provenance':provenance(),'sha256':sha256(out/'model_head.json'),
            'encoding':'zlib-base64','data':base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode()})
    else:
        report['runtime_recheck_scope']='archived 177M/adapter score tables only; not a deployable runtime candidate'
    report.update(phase='completed',all_pass=True,all_pass_scope='archive checks/search/reproduction; NOT quality or deployment acceptance',
                  acceptance_read=False,held_read=False,eligible_runtime_family=a.group in ('original','augmented'))
    write_json(out/'head-reassessment.json',report)
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',required=True,choices=('lexical','original','augmented','base177','adapter-original','adapter-anchored'))
    p.add_argument('--index',type=int,default=0,choices=range(3));p.add_argument('--registry',default='out/data')
    p.add_argument('--weights',default='models/rubert-tiny2');p.add_argument('--feature-cache',required=True)
    p.add_argument('--archive');p.add_argument('--out',default='out/reassessment');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE') or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch':
        p.error('CI workflow_dispatch only; no local, blind or protected IO')
    try:return run(a)
    except Exception as error:
        path=Path(a.out)/'head-reassessment.json';r=json.loads(path.read_text())if path.exists()else{'provenance':provenance()}
        import traceback
        r.update(all_pass=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc()[-6000:])
        write_json(path,r);raise


if __name__=='__main__':raise SystemExit(main())
