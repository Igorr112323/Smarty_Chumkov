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
    val_floor = metrics(val, lambda p:ensemble.decode(tables[p['pair_id']],base)) if floor is None else floor
    groups={g:[p for p in dev if p['dev_group']==g] for g in ('old','multi')}
    def control_dev(group):
        raw=metrics(groups[group],lambda p:ensemble.decode(tables[p['pair_id']],base))
        passed=sum((r:=metrics([p],lambda p:ensemble.decode(tables[p['pair_id']],base)))['span_level']['fp']==r['span_level']['fn']==0 for p in groups[group])
        return {'passed':passed,'total':len(groups[group]),'raw':raw}
    control={g:control_dev(g) for g in groups}
    caches={p['pair_id']:{} for p in val+dev}
    evaluated=0
    def evaluate(policy):
        nonlocal evaluated
        evaluated+=1;summed=[0]*16;dp={'old':0,'multi':0};dtp=0;dfp=0
        for p in val+dev:
            pid=p['pair_id'];spans=ensemble.decode(tables[pid],policy)
            key=tuple((s['start'],s['end']) for s in spans)
            cached=caches[pid].get(key)
            if cached is None:
                raw=metrics([p],lambda _:spans);m=raw['span_level']
                cached=counts(raw),m['fp']==m['fn']==0,m['tp'],m['fp']
                caches[pid][key]=cached
            if 'dev_group' in p:
                dp[p['dev_group']]+=int(cached[1])
                if p['dev_group']=='multi':dtp+=cached[2];dfp+=cached[3]
            else:summed=[x+y for x,y in zip(summed,cached[0])]
        raw=raw_from_counts(summed)
        feasible=(raw['token_level']['fpr']<=.35 and raw['span_level']['f1']>=val_floor['span_level']['f1']
                  and dp['old']==len(groups['old']) and dp['multi']>=control['multi']['passed']
                  and dtp>=control['multi']['raw']['span_level']['tp'])
        dev_key=(dp['old'],dp['multi'],dtp,-dfp)
        key=((int(feasible),)+dev_key+objective(raw) if priority=='class' else
             (int(feasible),)+objective(raw)+dev_key)
        return key,raw,{'old_passed':dp['old'],'old_total':len(groups['old']),'multi_passed':dp['multi'],
                        'multi_total':len(groups['multi']),'multi_tp':dtp,'multi_fp':dfp}
    grids={}
    for family in ensemble.FAMILIES:
        values=sorted({r['risk'] for p in val for r in tables[p['pair_id']]['rows'] if r['precision_type']==family})
        cap=40 if thorough else 24
        observed=values if len(values)<=cap else [values[round(i*(len(values)-1)/(cap-1))] for i in range(cap)]
        grids[family]=sorted({0.,1.,base['thresholds'][family],.2,.3,.4,.5,.6,.7,.8,.9}|
                             {max(0.,math.nextafter(v-base['margin'],-math.inf)) for v in observed})
    strength=(0.,.25,.5,.75,.9,1.)
    rules={'allow_unaligned_units':(False,True),'novel_unit_strength':(0.,.5,.75,.9),
           'unaligned_unit_scope':('sentence','all'),'primary_length_power':(0.,.025,.05,.1,.25,.5),
           'minimum_novel_words':(1.,2.,3.,4.),'split_min_alignment':(0.,.25,.5,.75),
           'split_coverage':(.5,.8,1.),'split_risk_drop':(.05,.15,.3,1.),
           'addition_support_cutoff':(1.,.9,.8,.7),'minimum_content_words':(2,3,4),
           'gate':tuple(sorted({base['gate'],0.,.003,.01,.03,.1,.3}))}
    def variant(current,name,value):
        p=copy.deepcopy(current)
        if name.startswith('cut:'):p['thresholds'][name[4:]]=value
        elif name.startswith('extra:'):p['secondary_strength_by_type'][name[6:]]=value
        else:p[name]=value
        return p
    best=None;summaries=[]
    for start in ((None,.4,.7) if thorough else (None,)):
        current=copy.deepcopy(base)
        current.update(decoder=multispan.EVIDENCE4,max_spans=0,allow_unaligned_units=True,novel_unit_strength=.75,unaligned_unit_scope='sentence',
                       secondary_strength_by_type={f:base.get('secondary_strength_by_type',{}).get(f,base['secondary_strength']) for f in ensemble.FAMILIES})
        if start is not None:current['thresholds']={f:start for f in ensemble.FAMILIES}
        key,raw,d=evaluate(current)
        steps=(list(rules.items()) if thorough else [])+ [('cut:'+f,grids[f]) for f in ensemble.FAMILIES]+[('extra:'+f,strength) for f in ensemble.FAMILIES]
        for _ in range(3 if thorough else 2):
            changed=False
            for name,values in steps:
                local=key,current,raw,d
                for value in values:
                    p=variant(current,name,value);pk,pr,pd=evaluate(p)
                    if pk>local[0]:local=pk,p,pr,pd
                if local[0]>key:changed=True;key,current,raw,d=local
            if not changed:break
        summaries.append({'policy':current,'val':compact(raw),'dev':d})
        if best is None or key>best[0]:best=key,current,raw,d
    if thorough:
        # Couple an extra-span threshold with its type cut; avoid max1-style
        # independent confusion assumptions in a structured decoder.
        for family in ensemble.FAMILIES:
            seed=best[1]
            for cut in grids[family]:
                for extra in strength:
                    p=variant(variant(seed,'cut:'+family,cut),'extra:'+family,extra)
                    pk,pr,pd=evaluate(p)
                    if pk>best[0]:best=pk,p,pr,pd
    if thorough:
        # Coupled high-confidence novelty and compound coverage can be invisible
        # to a coordinate walk: a route alone may add FP, a coverage change alone
        # may change no prediction. Still val+declared dev only, no blind input.
        seed=best[1]
        for scope in ('sentence','all'):
            for novelty in (0.,.5,.75,.9):
                for coverage in (.5,.65,.8,1.):
                    for power in (0.,.025,.1,.25):
                        for cut in grids['unsupported_addition']:
                            p=copy.deepcopy(seed)
                            p.update(allow_unaligned_units=True,unaligned_unit_scope=scope,
                                     novel_unit_strength=novelty,split_coverage=coverage,primary_length_power=power)
                            p['thresholds']['unsupported_addition']=cut
                            pk,pr,pd=evaluate(p)
                            if pk>best[0]:best=pk,p,pr,pd
    novelty_refinement=[]
    if thorough:
        # Fine val-derived strength intervals, not a manually chosen value for
        # one dev miss. Keep all other geometry/type cuts frozen in this stage.
        # Midpoints also represent the 'exclude this val boundary' side, which
        # an include-only nextafter grid can miss after floating arithmetic.
        seed=best[1]
        for scope in ('sentence','all'):
            boundaries={0.,1.,seed.get('novel_unit_strength',0.)}
            for p in val:
                table=tables[p['pair_id']]
                for row in table['rows']:
                    coordinate=(row['start'],row['end'])
                    if coordinate not in table['atomic_spans'] or (scope=='sentence'and coordinate not in table['sentence_units']):continue
                    if not multispan.evidence_allowed(row,seed):continue
                    evidence=row['precision_evidence']
                    if evidence['content_words']*(1.-evidence['aligned_content_recall'])<seed['minimum_novel_words']:continue
                    cut=seed['thresholds'][row['precision_type']]+seed['margin']
                    if cut<1.:
                        value=(row['risk']-cut)/(1.-cut)
                        if 0.<value<1.:boundaries.add(value)
            boundaries=sorted(boundaries)
            if len(boundaries)>160:boundaries=[boundaries[round(i*(len(boundaries)-1)/159)]for i in range(160)]
            grid=sorted(set(boundaries)|{(left+right)/2 for left,right in zip(boundaries,boundaries[1:])})
            for value in grid:
                policy=dict(seed,allow_unaligned_units=True,unaligned_unit_scope=scope,novel_unit_strength=value)
                pk,pr,pd=evaluate(policy)
                if pk>best[0]:best=pk,policy,pr,pd
            novelty_refinement.append({'scope':scope,'val_boundaries':len(boundaries),'grid_cells':len(grid)})
    return best,{'control':control,'val_floor':compact(val_floor),'cells':evaluated,'starts':summaries,
                  'novelty_refinement':novelty_refinement,
                  'priority':priority,'search':'coordinate, cut x extra-strength, coupled novelty/scope/coverage/primary/addition-cut, then val-excess interval refinement at fixed geometry; bounded and not exhaustive'}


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
              'all_pass':bool(key[0]),'class_closed_on_dev':passed['old_passed']==28 and passed['multi_passed']==20,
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
