"""Derived aggregate checks and paired contrasts. No project, examples or non-standard modules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
from tables63 import add_labels
ANNOTATION='4625b4132484c4ef40087e81571b5dcc95d835f53f3e56417604ab66d70c69ff'
FUNCTIONAL='2d0500cf7a3c6c518ca2a7e38a6227014e2536a8800bcb3a162c95a79b104d24'
def leader_path(it,primary):
    return ('measured/' if it['name']==primary else 'alternatives/')+it['name']+'.zip'
def cases(root):
    f=read(root/'frozen.json');primary=f['primary']
    d=read(root/'slate.json')
    options={it['name']:it for it in d['candidates']}
    for name in sorted(set(n for n in f['labels'].values() if n)):
        it=options[name]
        s=it['stage']
        rel=('unicode/releases/' if 'erratum' in it else 'ship'+suffix(s)+'/')+s+'/'+name+'.zip'
        yield name,it,rel,leader_path(it,primary)
def archives(root,base):
    cards=[]
    for name,it,_,path in cases(root):
        p=base/path
        package(p,it,it)
        f=read(root/'frozen.json')
        labels=' '.join(k for k,v in f['labels'].items() if v==name)
        field=('bytes','sha256','config','numerical_config','model_sha256','raw_weights','theta','share_calibration','web','manifest')
        cards.append(dict(method=name,rules=labels,path=path,**{k:it[k] for k in field}))
    return cards
def observations(ev,code,stats):
    record=ensure(ev/'audit/annotation.json',ANNOTATION)
    assert not record['semantic_labels_manually_verified']
    for n,count,groups in (('folds',654588,1188),('events',38400,256)):
        r=read(ev/'audit'/('check-'+n+'.json'))
        assert r['predictor_calls']==0 and r['protocol_version']==VERSION and r['mode']==n
        assert r['public_pair_evaluations']==count and r['response_groups']==groups
        assert r['script']==filehash(code/'liveaudit63.py') and r['independent']==filehash(code/'recount63.py')
    prev=read(ev/'audit/previous_m7.json')
    assert prev['original']==FUNCTIONAL and prev['protocol_version']==VERSION
    assert prev['m7']['rule53']['counts']['passed']==8 and prev['m7']['D-P-25858']['counts']['passed']==25
    frozen=read(ev/'frozen.json')
    obj=read(ev/'uncertainty.json')
    assert obj['code']==filehash(code/'bootstrap63.py')
    assert obj['frozen']==filehash(ev/'frozen.json')
    out=[]
    N=obj['N']
    assert N==10000 and frozen['primary']==obj['primary']
    conv={'token':'tokens','answer':'answers','candidate':'audit','one_to_one':'one','one-to-one':'one',
          'P':'precision','R':'recall','F':'f1','Q':'fpr'}
    for ix,scope in enumerate(('v7.T','gkf.T','val')):
        ds=obj['scopes'][scope];m=ds['cluster_count']
        assert ds['seed']==631234+ix and m==(131 if scope=='val' else 533)
        a=ds['results'][obj['primary']]
        u=fractions(a['counts'])
        for name,r in sorted(ds['results'].items()):
            main=name==obj['primary']
            model=name if main else (tab.VAL if scope=='val' else tab.REFS)[name]
            meta,b=stats[model,scope,5]
            x=fractions(b)
            assert r['counts']==list(b) and r['pass_D']==ok(b)
            assert 0<=r['bootstrap_pass_D']<=N and 0<=r['omit_pass_D']<=m
            pair=r.get('paired_bootstrap',{})
            if not main:
                assert sum(pair.values())==N
                assert pair['both']+pair['only_frozen']==a['bootstrap_pass_D']
                assert pair['both']+pair['only_control']==r['bootstrap_pass_D']
            for typ in ('metrics','frozen_minus_control'):
                if typ not in r:
                    assert main and typ!='metrics'
                    continue
                for key,val in r[typ].items():
                    z='.'.join(conv.get(part,part) for part in key.split('.'))
                    score=x[z] if typ=='metrics' else u[z]-x[z]
                    assert Fr(val['point'])==score and sum(val['pos_zero_neg'])==N
                    item=dict(scope=scope,method=model,comparison=typ,metric=z,point=str(score),components=m,
                        resamples=N,D_pass=r['bootstrap_pass_D'],leave_D=r['omit_pass_D'],
                        positive=val['pos_zero_neg'][0],equal=val['pos_zero_neg'][1],negative=val['pos_zero_neg'][2],
                        **{'D_'+k:pair.get(k) for k in ('both','only_frozen','only_control','neither')})
                    for kind,prefix in (('bootstrap','boot_'),('leave_one_out','leave_')):
                        ordered=list(map(Fr,val[kind]))
                        assert len(ordered)==5 and sorted(ordered)==ordered
                        for label,v in zip(('min','025','50','975','max'),ordered):
                            item[prefix+label]=str(v)
                    out.append(item)
    return out
def signal_tables(ev,stats):
    layers=[]
    abl=[]
    p=ev/'S/ablation'
    val=ensure(p/'validation.json',filehash(p/'validation.json'))
    assert val['slate']==filehash(ev/'slate.json') and val['start']==filehash(p/'start.json')
    data=ensure(p/'results.json',val['definition'])
    assert data['start']==val['start']
    def channels(scope,reference,k,record):
        count=record['token_positives'];neg=record['token_negatives']
        for key,q in record['channels'].items():
            den=q['auc_denominator'];num=q['auc_numerator']
            assert num<=den and den==2*count*neg and q['auc']==num/den
            layers.append(dict(scope=scope,reference=reference,fold=k,feature=key,
                positives=count,negatives=neg,auc=string((num,den)),auc_numerator=num,auc_denominator=den,
                mean=q['mean'],brier_sum=q['brier_sum'],brier_mean=q['brier_mean'],nll_mean=record['nll_mean']))
    for scope,z in data['metrics'].items():
        name,role,id=scope.split('.')
        ref=val['metrics'][int(id)-1]['reference']
        source='S/ablation/results.json'
        for k,a in enumerate(z['attention']['folds']+[z['attention']['total']]):
            fold=k if k<5 else 'micro'
            channels(name+'.'+role,ref,fold,a)
            for removed,q in z['counters'].items():
                assert add(q['folds'])==q['total']
                v=q['folds'][k] if k<5 else q['total']
                if removed=='intact':assert tuple(v)==tuple(stats[ref,name+'.'+role,k][1])
                add_labels(abl,name+'.'+role,ref,v,source,dict(fold=fold,removed=removed))
    for z in val['metrics']:
        ref=z['reference']
        channels('val',ref,'micro',z['attention'])
        for removed,q in z['counters'].items():
            add_labels(abl,'val',ref,q['total'],'S/ablation/validation.json',dict(fold='micro',removed=removed))
        meta,q=stats[ref,'val',5]
        add_labels(abl,'val',ref,q,meta['reference'],dict(fold='micro',removed='intact'))
    return layers,abl
def diagnostics(ev,code,base,stats):
    boot=observations(ev,code,stats)
    ch,abl=signal_tables(ev,stats)
    return {'archives.csv':archives(ev,base),'uncertainty.csv':boot,'signals.csv':ch,'ablation.csv':abl}

