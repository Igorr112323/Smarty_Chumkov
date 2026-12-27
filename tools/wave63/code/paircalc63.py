"""Matched documents with balanced, explicitly artificial assertions, after model freeze."""
from pathlib import Path
import sys,os,zlib,json,hashlib,datetime
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import filehash,read,sat,ensure,raw,sha,digest,listed,csvbytes,check_totals
from pathproof63 import longrows
import pairgen63 as gen,recount63
REG='e285d2a5a3964ec3b8cf6f77a77c17d788d6436ef6ffaf49f229eb2b0066e699'
APPS=('base','D','Q','E2')
NAMES=('base','rule53','D','Q','E2')
def readbatch(spec,base):
    indices=ensure(spec/'registration.json',REG)
    assert indices['plan']==filehash(spec/'plan.md')
    start=read(base/'start.json')
    assert start['reg']==REG and start['program']==indices['script']['pairrun63.py']
    final=read(base/'complete.json')
    assert final['start']==filehash(base/'start.json')
    assert final['synthetic_calls']==6144 and set(final['archives'])==set(APPS)
    assert not any(final[x] for x in ('val_calls','train_calls','protected_calls','m7_calls','ranking'))
    for k in APPS:
        parent=base/k
        top=ensure(parent/'complete.json',final['archives'][k])
        beginning=ensure(parent/'begin.json',top['begin'])
        assert top['calls']==1536 and beginning['archive']==indices['archives'][k]
        assert beginning['start']==final['start']
        assert set(top['groups'])==set(gen.GROUPS)
        for name in gen.GROUPS:
            q=ensure(parent/(name+'.json'),top['groups'][name])
            assert q['begin']==top['begin'] and q['count']==192
            sat([indices['utc'],start['utc'],beginning['utc'],q['utc'],top['utc'],final['utc']])
    return indices,final
def subsets(rows):
    yield 'all','all',list(range(len(rows)))
    for g in gen.GROUPS:yield g,'all',[j for j,r in enumerate(rows) if r['group']==g]
    for f in gen.FORMS:yield 'all',f,[j for j,r in enumerate(rows) if r['form']==f]
    for g in gen.GROUPS:
        for f in gen.FORMS:yield g,f,[j for j,r in enumerate(rows) if r['group']==g and r['form']==f]
def accuracy(x):
    return x[17]==0 and x[18]==0
def break_down(rows,mat,idx):
    a=Counter()
    assert len(idx)%4==0
    for start in range(0,len(idx),4):
        indices=idx[start:start+4]
        assert indices==list(range(indices[0],indices[0]+4))
        assert [bool(rows[j]['spans']) for j in indices]==[False,True,True,False]
        labels=[]
        strict=[]
        for left,right in [(indices[0],indices[2]),(indices[3],indices[1])]:
            assert rows[left]['model_output']==rows[right]['model_output']
            l,r=mat[left],mat[right]
            assert l[16]==l[18]==r[17]==r[19]==0
            outcome=('both' if r[16] else 'reverse') if l[17] else ('correct' if r[16] else 'neither')
            a[outcome]+=1
            yes=outcome=='correct'
            labels.append(yes)
            strict.append(yes and r[8]==1 and r[9]==r[10]==0)
            a['strict']+=strict[-1]
        a['both_orientations']+=all(labels)
        a['both_strict']+=all(strict)
    assert a['both_strict']<=a['both_orientations']<=len(idx)//4
    assert sum(a[x] for x in ('both','correct','reverse','neither'))==len(idx)//2
    assert a['strict']<=a['correct']<=len(idx)//2
    return dict(contrasts=len(idx)//2,**{n:a[n] for n in ('correct','reverse','both','neither','strict')},
                   squares=len(idx)//4,both_orientations=a['both_orientations'],both_strict=a['both_strict'])
def transitions(rows,mat,app):
    ids={(r['group'],r['site'],r['form'],r['doc_state'],r['answer_state']):j for j,r in enumerate(rows)}
    for i,j in gen.TRANSITIONS:
        first,second=gen.FORMS[i],gen.FORMS[j]
        pairs=Counter()
        for r in rows:
            if r['form']!=first:continue
            left,right=(ids[r['group'],r['site'],side,r['doc_state'],r['answer_state']] for side in (first,second))
            assert bool(rows[left]['spans'])==bool(rows[right]['spans'])
            if first in ('noise_first','quote','long_first') and second!='paraphrase':
                assert rows[left]['model_output']==rows[right]['model_output']
            else:assert rows[left]['document_text']==rows[right]['document_text']
            old,new=map(accuracy,(mat[left],mat[right]))
            pairs['both_right' if old and new else 'lost' if old else 'gained' if new else 'both_wrong']+=1
        assert sum(pairs.values())==192
        yield dict(model=app,first=first,second=second,n=192,changed=pairs['gained']+pairs['lost'],
             gained=pairs['gained'],lost=pairs['lost'],both_right=pairs['both_right'],both_wrong=pairs['both_wrong'])
def input_records(rows,base,body):
    assert set(body)==set(NAMES)
    outputs={'rule53':body['rule53']}
    for key in APPS:
        out=body[key]
        assert len(out)==len(rows)
        for k,topic in enumerate(gen.GROUPS):
            q=read(base/key/(topic+'.json'))
            assert digest(out[k*192:(k+1)*192])==q['fields']
        outputs[key]=[x['spans'] for x in out]
    for key,spans in outputs.items():
        assert len(spans)==len(rows)
        for r,pp in zip(rows,spans,strict=True):
            a=r['model_output']
            for x in pp:
                l,h=x['start'],x['end']
                assert type(l)==type(h)==int and 0<=l<=h<len(a)
                if 'text' in x:assert x['text']==a[l:h+1]
    return outputs
def compute(rows,body,outputs,measure=None):
    labels=[recount63.evidence(r) for r in rows]
    measured={}
    views=[];squares=[];pairs=[]
    for app in NAMES:
        material=[f(pred) for f,pred in zip(labels,outputs[app],strict=True)]
        stats=[]
        for group,form,ix in subsets(rows):
            sample=[rows[k] for k in ix]
            pred=[outputs[app][k] for k in ix]
            vals=recount63.total([material[k] for k in ix])
            assert check_totals(vals,len(ix))
            assert vals[0]+vals[2]==vals[16]+vals[18]==vals[17]+vals[19]==len(ix)//2
            if measure is not None:
                actual=measure(sample,pred)
                recount63.verify_levels(actual,vals)
            outcome=break_down(rows,material,ix)
            assert vals[16]==outcome['correct']+outcome['both']
            assert vals[17]==outcome['reverse']+outcome['both']
            meta=dict(model=app,kind=group,form=form,n=len(sample))
            squares.append(dict(meta,**outcome))
            views.extend(longrows(meta,vals))
            stats.append(dict(meta,values=vals,squares=outcome))
        assert len(stats)==81
        for z in [stats[1:9],stats[9:17],stats[17:]]:
            assert recount63.total(a['values'] for a in z)==stats[0]['values']
            assert all(sum(a['squares'][n] for a in z)==v for n,v in stats[0]['squares'].items())
        measured[app]=stats
        pairs.extend(transitions(rows,material,app))
    same=sum(raw(a)==raw(b) for a,b in zip(body['Q'],body['E2'],strict=True))
    delta=sum(recount63.tos(a)!=recount63.tos(b) for a,b in zip(outputs['Q'],outputs['E2'],strict=True))
    assert len(views)==2430 and len(squares)==405 and len(pairs)==35
    check=dict(summary=digest(measured),transitions=digest(pairs),identical_fields=same,total_fields=1536,
             changed_coordinates=delta,objects=len(measured)*len(rows),groups=len(squares),
             compared_levels=len(views),contrasts=768,full_squares=384)
    return check,{'contrast-metrics.csv':views,'contrast-pairs.csv':squares,'contrast-changes.csv':pairs}
def protocol(kit):
    import importlib.util
    p=kit/'source/protocol/coverage.py'
    name='contrast_numeric_reference'
    spec=importlib.util.spec_from_file_location(name,p)
    report=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    root=kit/'source/compact'
    sys.path.insert(0,str(root))
    from spanver import evaluate,protocol_candidates
    sys.path.pop(0)
    assert Path(evaluate.__file__).resolve()==root/'spanver/evaluate.py'
    assert Path(protocol_candidates.__file__).resolve()==root/'spanver/protocol_candidates.py'
    def score(rows,pred):
        stream=iter(pred)
        return report.metrics(rows,lambda x:next(stream))
    return score
def prove(ev,src,kit,deep=False):
    base=ev/'contrasts'
    binding,final=readbatch(base,base)
    assert filehash(base/'complete.json')=='818d3ce49ac2976c8d5050c0e27624398ee2bbfda844dc7eb742865086b103b8'
    record=read(base/'score.json')
    assert record['complete']==filehash(base/'complete.json') and record['reg']==REG
    sat([final['utc'],record['utc']])
    assert binding['script']['pairgen63.py']==filehash(Path(gen.__file__))
    assert binding['script']['recount63.py']==filehash(Path(recount63.__file__))
    assert record['scripts']=={name:filehash(src/'code'/name) for name in ('pairscore63.py','paircalc63.py')}
    assert filehash(Path(__file__))==record['scripts']['paircalc63.py']
    for name,h in binding['script'].items():assert h==filehash(listed(src/'code',name))
    assert binding['approved']==read(ev/'audit/open.json')['approved']
    assert binding['freeze']==filehash(ev/'frozen.json')
    assert binding['python']==read(ev/'audit/environmentF.json')['python310_exe']
    assert binding['archives']['base']==read(ev/'audit/baseline.json')['sha256']
    assert binding['archives']['D']==read(ev/'audit/replay62.json')['package']
    assert binding['archives']['Q']==filehash(kit/'measured/Q-18651.zip')
    assert binding['archives']['E2']==filehash(kit/'runtime/spanver-0.4.0.zip')
    assert binding['only_synthetic'] and not any(binding[key] for key in
           ('real_texts','model_changes','train','validation','acceptance','ranking'))
    rows=gen.cases()
    assert gen.audit(rows)==binding['sample']
    package=base/'artificial.z'
    assert filehash(package)==record['artificial']
    data=json.loads(zlib.decompress(package.read_bytes()))
    checked=input_records(rows,base,data)
    report,out=compute(rows,data,checked,protocol(kit) if deep else None)
    assert report==record['audit']
    return out
