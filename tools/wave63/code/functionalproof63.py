"""Semantic acceptance and synthetic probes. No test examples or program under test required."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
from tables63 import add_labels
def analogues(x):
    assert x['protocol_version']==VERSION
    out=[]
    levels=('span_coverage','span_coverage_1to1','span_strict','token_level','pair_existence','fragment_candidate_level')
    for i,n in enumerate(levels):
        q=x[n]
        block=[q.get(k) for k in ('tp','fp','fn','tn')]
        assert (block[-1] is None)==(i<3)
        for key,value in counts(block).items():
            ratio_=ratio(value)
            if ratio_ is None:assert q.get(key) is None
            else:assert abs(q[key]-float(ratio_))<1e-14
            if 'denominators' in q:assert q['denominators'][key]==(value[1] if value is not None else None)
        out.extend(0 if p is None else p for p in block)
    out.append(x[levels[-1]]['out_of_universe_predictions'])
    check_totals(out,x['n_pairs'])
    return out
def semantic(ev,code):
    d=ev/'function'
    release=read(d/'operations/identity.json')
    m7=read(d/'m7.json')
    before=ensure(d/'m7.begin.json',m7['start'])
    assert (not m7['contract_approval']) and before['only_synthetic_m7']
    assert before['binary']==release['exe'] and m7['zip']==release['zip']==before['release']
    assert before['native_freeze']==filehash(d/'operations/identity.json')
    assert before['script']==filehash(code/'semantic63.py') and before['independent']==filehash(code/'recount63.py')
    assert before['fixture']==m7['fixture']=='d1609096e8d5cc03b9073f114dd6ba0e50ba35d7a14a91de17011f0c2be6f32e'
    assert before['test']==m7['test']=='03dee2fe2a8cdb77d4586b7a01a454def4f0cab378561b3306a9ddda43cb574a'
    assert m7['counters']==analogues(m7['metrics'])
    sat([release['utc'],before['utc'],m7['utc']])
    old=read(ev/'audit/previous_m7.json')
    assert old['original']==before['reference'] and old['fixture_sha']==before['fixture'] and old['test_sha']==before['test']
    stats=[]
    for name,row in [*old['m7'].items(),(m7['method'],m7)]:
        values=analogues(row['metrics'])
        rec=row['counts']
        assert rec['rows']==rec['passed']+rec['failed']==32 and rec['clean']==8
        passed=rec['passed']==32
        pos=rec['passed']-rec['clean_pass']
        if name==m7['method']:
            assert passed==m7['all_pass'] and pos==m7['positive_pass']
            assert values==m7['counters']
        meta=dict(cases=32,criterion='32/32',passed=rec['passed'],failed=rec['failed'],pass_M7=passed,
                  schema_ok=rec['schema'],semantic_ok=rec['semantic'],clean=rec['clean'],clean_ok=rec['clean_pass'],
                  other=32-rec['clean'],other_ok=pos,type_match=row['metrics']['type_correct'],matched=values[8])
        add_labels(stats,'M7',name,values,'function/m7.json' if name==m7['method'] else 'audit/previous_m7.json',meta)
    return stats
def probes(ev,code):
    folder=ev/'function/own'
    runs=read(folder/'index.json')
    start=ensure(folder/'start.json',runs['start'])
    slate=ensure(ev/'slate.json',start['slate'])
    archive=ensure(folder/'controls.json',runs['control'])
    assert archive['code']==start['script']==filehash(code/'compareprobes63.py')
    assert archive['test']==start['test']==filehash(code/'probes63.py')
    assert runs['primary']==read(ev/'frozen.json')['primary']
    assert start['cases']==runs['n']==archive['n']==56
    items={i['name']:i for i in slate['candidates']}
    assert len(items)==len(runs['releases'])==253
    records=[]
    def emit(name,ref,table,zip_sha):
        other=[v for field,v in table.items() if field!='all']
        total=table['all']
        assert total['n']==56
        assert total['total']==add([v['total'] for v in other])
        for key in ('n','passed','clean','clean_pass','positive','positive_pass'):
            assert total[key]==sum(x[key] for x in other)
        for label,block in table.items():
            n=block['n']
            assert block['clean']+block['positive']==n and block['clean_pass']+block['positive_pass']==block['passed']
            check_totals(block['total'],n)
            add_labels(records,label,name,block['total'],ref,dict(artifact=zip_sha,cases=n,passed=block['passed'],
                clean=block['clean'],clean_pass=block['clean_pass'],positive=block['positive'],positive_pass=block['positive_pass']))
    for name,it in archive['items'].items():emit(tab.VAL[name],'function/own/controls.json',it['metrics'],it['provenance'])
    for name,h in runs['releases'].items():
        f=folder/'releases'/(name+'.json')
        d=ensure(f,h)
        assert d['test']==start['test'] and d['start']==runs['start'] and d['method']==name
        assert d['final']==(name==runs['primary']) and d['calls']==56
        assert d['sha256']==(start['release'] if d['final'] else items[name]['sha256'])
        emit(name,f.relative_to(ev).as_posix(),d['metrics'],d['sha256'])
    return records
def frequencies(events,tag):
    return [{'target':str(value),'error':str(err),'n':count} for (value,err),count in
        sorted(collections.Counter((Fr(r['actual']),Fr(r[tag])) for r in events).items())]
def histogram(d):
    answer={'actual':{},'folds':{}}
    for kind,events in d['production']['errors'].items():
        answer['actual'][kind]=frequencies(events['observations'],'error')
    for k,v in d['diagnostic']['fold'].items():
        answer['folds'][k]={role:{col:frequencies(rows,col) for col in ('absolute_error','identity_error','exact_error')}
                for role,rows in v['observations'].items()}
    return answer
def acc(entries,bound):
    n=sum(z['n'] for z in entries)
    worst=max(Fr(z['error']) for z in entries)
    mean=sum(z['n']*Fr(z['error']) for z in entries)/n
    misses=sum(z['n'] for z in entries if Fr(z['error'])>bound)
    return dict(n=n,mae=str(mean),maximum=str(worst),outside=misses,passed=not misses)
def calibration(ev,code):
    d=ev/'function'
    hist=read(d/'histogram.json')
    rec=read(d/'calibration.json')
    folds=read(ev/'calibration/diagnostic.json')
    bare=read(ev/'calibration/foldmix.json')
    start=ensure(d/'mixstart.json',rec['started'])
    assert rec['runtime']==filehash(d/'runtime.json') and rec['release']==read(d/'runtime.json')['sha256']
    assert rec['basis']==start['basis'] and rec['basis']['config_sha']==CAL
    assert rec['script']==start['script']==filehash(code/'checkmix63.py')
    assert rec['basis']['identity_exact'] and rec['all_signals_and_shares_equal']
    assert not rec['actual_ai_authorship'] and not rec['basis']['locally_refitted']
    assert not folds['actual_release_curve'] and not folds['installed'] and folds['ci']==CAL
    assert folds['prior']==bare['aggregate_of'] and not bare['used_global_curve']
    assert folds['source']==filehash(code/'mixdiag63.py')
    assert folds['schemes']==bare['folds']
    bound=Fr(rec['threshold'])
    assert bound==Fr(3,20) and Fr(folds['criterion'])==bound
    items=[]
    def record(version,scope,fold,part,col,target,entries,values):
        stats=acc(entries,bound)
        detail=dict(role=version,scheme=scope,fold=fold,part=part,variant=col,group=target,**stats,threshold=str(bound),
                    margin=str(bound-Fr(stats['maximum'])),max_float=values.get('max_float'),
                    outside_float=values.get('outside_float'),changed=values.get('distinct_gate'))
        for key,v in stats.items():
            label=key if key in values else {'n':'count','outside':'above'}[key]
            assert values[label]==v,(part,key,values[label],v)
        if 'max_float' in values:
            assert values['distinct_gate']==0 and (values['max_float']<=float(bound))==stats['passed']
        items.append(detail)
    def one(version,scope,fold,part,col,entries,base):
        targets=['0','1/4','1/2','3/4','1']
        assert set(r['target'] for r in entries)==set(targets)
        for t in ('all',*targets):
            subset=[r for r in entries if r['target']==t] if t!='all' else entries
            if col=='product':
                reference=base['summary'] if t=='all' else base['by_target'][t]
            else:reference=(base['total'] if t=='all' else base['by_target'][t])[col]
            record(version,scope,fold,part,col,t,subset,reference)
    for kind,data in rec['errors'].items():
        one('frozen','public','full',kind,'product',hist['actual'][kind],data)
    assert rec['calls']==sum(x['summary']['n'] for x in rec['errors'].values())==210
    for k,q in rec['M8'].items():
        part='val' if k=='validation' else 'train'
        assert q==rec['errors'][part]['summary']
        record('M8','public','full',k,'product','all',hist['actual'][part],q)
    assert rec['M8_passed']==all(measure['passed'] for measure in rec['M8'].values())
    pooled=collections.defaultdict(list)
    for k,detail in folds['fold'].items():
        assert detail['fit']=='A' and detail['parameters']['n']==60
        for role,base in detail['reports'].items():
            for col,entries in hist['folds'][k][role].items():
                scheme=detail['scheme']
                one('diagnostic',scheme,detail['index'],role,col,entries,base)
                pooled[scheme,role,col].extend(entries)
                if role in ('A','C','T') and col=='identity_error':
                    v=bare['data'][k][role]['summary']
                    assert Fr(v['maximum'])==Fr(base['total'][col]['maximum'])
                    assert v['n']==base['total'][col]['count'] and v['excesses']==base['total'][col]['above']
    for (scheme,role,col),entries in pooled.items():
        one('diagnostic',scheme,'micro',role,col,entries,folds['combined'][scheme][role])
    return items
def tests(ev,code):
    return {'semantic.csv':semantic(ev,code),'probes.csv':probes(ev,code),'calibration.csv':calibration(ev,code)}

