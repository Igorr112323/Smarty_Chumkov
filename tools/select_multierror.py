"""CI-only v4 class selection: approved val + OLD dev28 + NEW multi-error dev20.

NO acceptance fixture/diagnostic import or read. Keep original candidates,
risks, inclusive coordinates and frozen evaluator. Full trace is separate.
"""
import argparse
import base64
import copy
import json
import math
import os
from pathlib import Path
import sys
import zlib
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, fast_features, model_features, multispan, precision, span_confidence
from spanver.evaluate import metrics
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.tune_type_thresholds import counts, raw_from_counts, objective
from tools.select_multispan import observe, diagnostics
from tools.sweep_detector import compact


def development():
    result=[]
    for name,prefix in (('semantic_dev_v1.json','dev-old-'),('multierror_dev_v3.json','dev-multi-')):
        for c in json.loads((ROOT/'tests/fixtures'/name).read_text())['cases']:
            result.append({'pair_id':prefix+str(c['id']),'model_output':c['answer'],'document_text':c['document'],
                           'spans':c['oracle_spans'],'dev_group':'old' if prefix=='dev-old-' else 'multi'})
    return result


def search(val, dev, tables, base, *, priority='class', thorough=True, floor=None):
    """Compatibility entry point: old F1/dev floors no longer select a cell."""
    from tools.operating_point import search as free_search, objective
    policy, result, receipt = free_search(val, dev, tables, base,
                                         cap=32 if thorough else 24)
    raw, groups = result['val'], result['dev']
    detail={'old_passed':groups['old']['passed'],'old_total':groups['old']['total'],
            'multi_passed':groups['multi']['passed'],'multi_total':groups['multi']['total'],
            'multi_tp':groups['multi']['raw']['span_level']['tp'],
            'multi_fp':groups['multi']['raw']['span_level']['fp']}
    receipt.update(legacy_priority_ignored=priority, inherited_floor_argument_ignored=floor is not None)
    return (objective(result),policy,raw,detail),receipt


def run(a):
    train,val,data=load_registry(a.registry,with_provenance=True)
    head=ensemble.load_head(weights=a.weights)
    cached,original=load_cache(a.feature_cache,data,head['weights_sha256'])
    dev=development();bundle=model_features.load_model(a.weights);bundle['torch'].set_num_threads(1)
    raw={p['pair_id']:cached[split][p['pair_id']] for split,pairs in (('train',train),('val',val)) for p in pairs}
    for p in dev:raw[p['pair_id']]=fast_features.feature_table(bundle,p['model_output'],p['document_text'])[0]
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    result={'provenance':provenance(),**data,'scope':'class fix selected only on val+old28dev+new20multierror; no blind input/held',
            'base_head_sha256':sha256(ensemble.DEFAULT_HEAD),'feature_cache_source':original['provenance'],
            'dev_files_sha256':{n:sha256(ROOT/'tests/fixtures'/n)for n in ('semantic_dev_v1.json','multierror_dev_v3.json')},'backends':{}}
    lexical=None
    for backend,alpha in (('lexical',0.),('ensemble',head['policy']['alpha'])):
        tables={p['pair_id']:multispan.with_units(precision.apply(ensemble.score_table(raw[p['pair_id']],head,alpha),p['model_output'],p['document_text']),p['model_output']) for p in train+val+dev}
        base=copy.deepcopy(multispan.lexical_config()['policy'] if backend=='lexical' else head['policy'])
        _,control,_=observe(val,tables,base)
        (key,policy,selected,passed),selection=search(val,dev,tables,base)
        train_obs,traw,_=observe(train,tables,policy);val_obs,vraw,_=observe(val,tables,policy)
        assert compact(selected)==compact(vraw)
        prior=min(1-1e-12,max(1e-12,sum(y for _,y in train_obs)/max(1,len(train_obs))))
        calibration=span_confidence.fit(val_obs,prior)
        dev_cases=[]
        for p in dev:
            trace={};predicted=multispan.anchored(tables[p['pair_id']],policy,trace=trace)
            assert predicted==ensemble.decode(tables[p['pair_id']],policy)
            dev_cases.append({'pair_id':p['pair_id'],'group':p['dev_group'],'prediction':predicted,
                              'span':metrics([p],lambda _:predicted)['span_level'],'decoder_trace':trace})
        result['backends'][backend]={'control':control,'val':vraw,'train':traw,'policy':policy,'dev':passed,'selection':selection,
              'all_pass':vraw['token_level']['fpr']<=.35,'class_closed_on_dev':passed['old_passed']==28 and passed['multi_passed']==20,
              'diagnostics':diagnostics(val,raw,tables,policy),
              'development_diagnostics':diagnostics(dev,raw,tables,policy),
              'development_cases':dev_cases}
        if backend=='ensemble':head.update(policy=policy,span_calibration=calibration,decoder_selection_source=provenance())
        else:lexical={'schema':multispan.EVIDENCE4,'policy':policy,'span_calibration':calibration,
                       'ranker_sha256':sha256(ROOT/'spanver/ranker_weights.json'),'precision_sha256':sha256(ROOT/'spanver/precision_config.json'),
                       'training_data_sha256':data['training_data_sha256'],'selection_source':provenance()}
    write_json(out/'model_head.json',head);write_json(out/'multispan_config.json',lexical)
    result.update(head_sha256=sha256(out/'model_head.json'),lexical_config_sha256=sha256(out/'multispan_config.json'),
                  all_pass=all(e['all_pass']for e in result['backends'].values()))
    write_json(out/'multierror-selection.json',result)
    write_json(out/'decoder-candidate.json',{'provenance':provenance(),'head_sha256':result['head_sha256'],
        'head_zlib_base64':base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode(),
        'lexical_config':lexical,'lexical_config_sha256':result['lexical_config_sha256']})
    return int(not result['all_pass'])


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry',default='out/data');p.add_argument('--weights',default='models/rubert-tiny2')
    p.add_argument('--feature-cache',required=True);p.add_argument('--out',default='out/multierror-selection');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):p.error('CI only; no held context')
    return run(a)


if __name__=='__main__':raise SystemExit(main())
