"""Read-only CI curve checks, full public product equivalence and limitations of the mixture signal."""
from funcbase63 import *
from continuity63 import source
import calibration62 as old
import mixdiag63
from tools.calibrate_ai_share import mixtures,errors
from spanver import share_calibration as cal
import io,contextlib,re,random
CALIB='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
MIX='3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4'
RECEIPT='4dffbd4840e2cf213ad515ba2aa5b001b27c76aeac8b0855beca488e400f428a'
PRIOR='0ca9cbbcf611a7ce96ed6d8e4a55bcf21a7b6f4f0ecdd2da00e523e156a1ccb1'
OUT=FUNCTION/'calibration.json'
LIMIT=F(3,20)
def ci(train,v):
    assert sha(cal.FILE)==CALIB and sha(Path(old.__file__))==PRIOR
    p=read(cal.FILE)
    src=ROOT/'data/share_calibration_evidence.json'
    reference=read(src)
    assert sha(src)==RECEIPT and reference['config_sha256']==CALIB
    assert p['source_mixtures_sha256']==MIX
    assert not p['ai_origin_ground_truth'] and p['validation_accepted']
    assert p['training_source']['run_id']==reference['provenance']['run_id']
    assert p['approved_data_manifest_sha256']==sha(ROOT/'data/frozen_manifest.json')
    assert p['accepted_backends']['lexical'] and p['contract_backend']=='lexical'
    cfg=p['curves']['lexical']
    assert cfg['observations']==60 and cfg['slope']==1 and cfg['intercept']==0
    with contextlib.redirect_stdout(io.StringIO()):groups={'train':mixtures(train,'train'),'val':mixtures(v,'val')}
    h=hashlib.sha256()
    for split,seq in groups.items():
        assert len(seq)==(60 if split=='train' else 30)
        for r in seq:
            r['text']='\n'.join(c['text'] for c in r['components'])
            r['serialization']='newline preserves every sampled source unit, including punctuation-free terminals'
            r['lexical']=cal.copy_novelty(r['text'],r['document'])
            h.update((json.dumps(dict(r,split=split),ensure_ascii=False)+'\n').encode('utf8'))
    assert h.hexdigest()==MIX
    tab=groups['train']
    pairs=[(r['lexical'],r['share']) for r in tab]
    assert old.exact_check(pairs)
    aux={}
    for k,r in enumerate(tab):
        without=pairs[:k]+pairs[k+1:]
        without_g=[v for v,x in zip(pairs,tab,strict=True) if x['group']!=r['group']]
        assert len(without)==59 and len(without_g)==55
        assert old.exact_check(without) and old.exact_check(without_g)
        aux[r['group']]=True
    assert len(aux)==12
    hist=read(BASELINE/'evidence/calibration.json')
    assert hist['source_sha']==MIX and hist['config_sha']==CALIB
    for key,name in (('validation','val'),('leave_one_mixture_out','train'),('leave_one_source_group_out','train')):
        assert hist['details'][key]==errors(groups[name],cfg,'lexical')
    rows={label:[(r['text'],r['document'],r['group'],r['share']) for r in vals] for label,vals in groups.items()}
    return rows,dict(checked_leave_one_out=len(tab),group_count=len(aux),checked_group_observations=len(tab),
          curve=cfg,former_sha=sha(BASELINE/'evidence/calibration.json'),source_sha=MIX,config_sha=CALIB,metadata_sha=RECEIPT,
          ci_run=p['training_source']['run_id'],identity_exact=True,locally_refitted=False)
def recreated(g,v):
    # Exact generator of wave 62, with the pairs retained in memory for the public API.
    rng=random.Random(20261226);starts=[];edges={}
    for row in g:
        w=re.findall(r'[A-Za-zА-Яа-яЁё]+',row['model_output'].lower())
        if w:
            starts.append(w[0])
            for a,b in zip(w,w[1:]):edges.setdefault(a,[]).append(b)
    def draw():
        tokens=[rng.choice(starts)]
        for _ in range(11):tokens.append(rng.choice(edges.get(tokens[-1],starts)))
        return ' '.join(tokens).capitalize()+'.'
    gen=[]
    for i,(d,pool) in enumerate(old.source_groups(v)):
        x=[draw() for _ in range(4)]
        for k in range(5):gen.append(('\n'.join(x[:k]+pool[k:]),d,i,k/4))
    expected=old.generated(g,v)
    assert expected==read(BASELINE/'evidence/calibration.json')['generated']
    assert len(gen)==len(expected['rows'])==60
    for (a,d,i,y),row in zip(gen,expected['rows'],strict=True):
        assert i==row['group'] and y==row['target'] and cal.estimate(a,d)[0]==row['predicted']
    return gen
def limitations():
    # Slot roles, not actual authorship. Vary the parity across the 12 sources.
    rows=[]
    for i in range(12):
        positions=('Сводку','Таблицу','Заявку','Схему')
        times=('в понедельник','во вторник','в среду','в четверг')
        original=[f'{obj} передали в отдел {i+1} {t}.' for obj,t in zip(positions,times,strict=True)]
        altered=[f'{t.capitalize()} в отдел {i+1} передали {obj.lower()}.' for obj,t in zip(positions,times,strict=True)]
        d='\n'.join(original)
        for k in range(5):
            src=[(original[j] if (i+j)%2==0 else f'Отдел {i+1} получил {positions[j].lower()} {times[j]}.')
                  if j<k else (original[j] if (i+j)%2 else altered[j]) for j in range(4)]
            rows.append(('\n'.join(src),d,i,k/4))
    return rows
def populate():
    g,v,t,splits,groups,receipt=source()
    rows,proof=ci(t,v)
    rows.update(generated=recreated(g,v),stress=limitations())
    assert list(map(len,rows.values()))==[60,30,60,60]
    return rows,proof
def stats(out):
    vals=[F(t['error']) for t in out]
    v=[t['float_error'] for t in out]
    return dict(n=len(vals),maximum=str(max(vals)),max_float=max(v),mae=str(sum(vals)/len(vals)),
                mae_float=sum(v)/len(v),outside=sum(e>LIMIT for e in vals),outside_float=sum(e>.15 for e in v),
                distinct_gate=sum((e>LIMIT)!=(u>.15) for e,u in zip(vals,v,strict=True)),passed=max(vals)<=LIMIT and max(v)<=.15)
def assess(examples,answers):
    obs=[]
    for (a,d,id_,target),r in zip(examples,answers,strict=True):
        y,raw,ok,done,author,schema=r
        assert schema=='sentence-copy-novelty-v1' and ok and done and not author
        ref,meta=cal.estimate(a,d)
        assert ref==y and meta['ai_share_raw']==raw
        err=abs(F(str(y))-F(str(target)))
        obs.append(dict(group=id_,actual=str(F(str(target))),signal=raw,estimate=y,error=str(err),float_error=abs(y-target)))
    return dict(observations=obs,summary=stats(obs),by_target={t:stats([z for z in obs if z['actual']==t]) for t in mixdiag63.TARGETS})
def report():
    meta,info,z,folder=start_proof('checkmix63')
    if OUT.is_file():return registered(OUT,meta)
    assert info['calibration']==CALIB
    cohorts,basis=populate()
    input_hash={key:digest(data) for key,data in cohorts.items()}
    marker=FUNCTION/'mixstart.json'
    lock(marker,dict(meta,basis=basis,inputs=input_hash))
    data=[(a,d) for v in cohorts.values() for a,d,_,_ in v]
    answers=run_process(folder,info['name'],'mixtures',data)
    values=iter(answers['records'])
    summary={k:assess(rows,[next(values) for _ in rows]) for k,rows in cohorts.items()}
    assert next(values,None) is None
    ci_targets={'validation':'val','leave_one_mixture_out':'train','leave_one_source_group_out':'train'}
    prev=read(BASELINE/'evidence/calibration.json')['summary']
    M8={}
    for k,role in ci_targets.items():
        s=summary[role]['summary']
        assert prev[k]['max_error']==s['max_float'] and s['n']==prev[k]['n']
        M8[k]=s
    assert sha(cal.FILE)==CALIB and basis['identity_exact']
    return lock(OUT,dict(meta,started=sha(marker),basis=basis,calls=answers['count'],errors=summary,threshold=str(LIMIT),
           responses=digest(answers),all_signals_and_shares_equal=True,M8=M8,M8_passed=all(row['passed'] for row in M8.values()),
           actual_ai_authorship=False))
if __name__=='__main__':
    if sys.argv[1:]==['--lineage']:
        assert plan('functional')==PIN
        cohorts,basis=populate()
        print('mixtures source verified',basis['source_sha'],[len(z) for z in cohorts.values()])
        print('curve',basis['curve'])
    else:
        assert not sys.argv[1:]
        x=report()
        print('M8 on source mixtures',x['M8_passed'],[(k,v['summary']['maximum']) for k,v in x['errors'].items()])
