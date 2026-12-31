"""End-to-end component proof and a separate rehearsal on never-fitted imaginary strings."""
from cached65 import *
from replay65 import VERSIONS
import subprocess
WORKER=U/'shipchild65.py'
WORKER_SHA='ea5d61cabcbdbde2fff80ba8c3805084a5595528a4a9b6f4cc57e1f22eb12cfe'
PROG=Path(__file__).resolve()
def candidate(box,ver,items,receipt):
    assert sha(WORKER)==WORKER_SHA
    exe=Path(os.environ['PY10']) if ver==VERSIONS[0] else Path(sys.executable)
    fast=receipt['recipe']['fast']
    cmd=[str(exe),'-I','-B','-S','-X','utf8',str(WORKER),receipt['manifest'],fast,receipt['recipe']['method']]
    proc=subprocess.run(cmd,cwd=box/'expanded',input=zlib.compress(jbytes(items),2),capture_output=True,timeout=1800)
    if proc.returncode:
        tt=proc.stderr.decode('utf8','replace').splitlines()
        print([s[:180]for s in tt if ('shipchild65.py' in s or s.strip().startswith('assert ') or s.startswith('AssertionError') or 'Error:' in s)][-6:])
        raise RuntimeError('execution of complete candidate')
    result=json.loads(zlib.decompress(proc.stdout))
    assert result['version']==ver and result['executable']==sha(exe) and result['fast']==fast
    assert result['calls']==len(result['outputs'])==len(items) and result['manifest']==receipt['manifest']
    return result
def independent_pred(raw,a,d,family,params,weights):
    # Start from separate raw predictions, apply unmodified Python research code.
    from width import widen65
    if family=='width':return widen65.restore(raw,a,d,params,fast=weights['fast'])
    if family=='style':
        from style import style65
        return style65.restore(raw,a,d,params,fast=(weights['fast'],weights['style']))
    raise ValueError('unregistered family')
def direct_compare(items,reference,testing,info,weights):
    assert len(items)==len(reference)==len(testing)
    params=info['settings'];family=info['family']
    projection=[];diff=Counter();records=[]
    for idx,((a,d),raw,r) in enumerate(zip(items,reference,testing,strict=True)):
        with lexical_session():pred=independent_pred(raw['spans'],a,d,family,params,weights)
        stable(pred,a)
        risk=round(max((s['risk'] for s in pred),default=0.),4)
        main={**raw,'spans':pred,'answer_risk':risk}
        main['meta']=dict(raw['meta'],n_spans=len(pred),reliability=round(1-risk,6),path=raw['meta']['method'],rule_variant=info['method'])
        observed=dict(r,meta={n:v for n,v in r['meta'].items() if n not in ('token_feature_schema','token_feature_means','tokens')})
        if jbytes(main)!=jbytes(observed):
            diff['coordinate']+=independent.tos(pred)!=independent.tos(r['spans'])
            diff['span']+=pred!=r['spans']
            diff['meta']+=main['meta']!=observed['meta']
            diff['any']+=1
        projection.append(observed)
        records.append(independent.tos(pred))
    print('Integrated calls',len(items),'differences',dict(diff),flush=True)
    assert not diff,diff
    return dict(calls=len(items),different=0,full_fields=digest(projection),spans=digest(records),features_separate=True)
def compare_env(outputs):
    a,b=map(outputs.get,VERSIONS)
    assert len(a)==len(b)>0
    mismatch=0;maxdev=0.
    for left,right in zip(a,b,strict=True):
        left=dict(left,meta=dict(left['meta']));right=dict(right,meta=dict(right['meta']))
        x=left['meta'].pop('token_feature_means');y=right['meta'].pop('token_feature_means')
        maxdev=max([maxdev]+[abs(u-v)for u,v in zip(x,y,strict=True)])
        mismatch+=jbytes(left)!=jbytes(right)
    assert not mismatch and maxdev<=1e-10,(mismatch,maxdev)
    return dict(different=mismatch,token_mean_max=maxdev,comparisons=len(a))
def fiction():
    rows=[]
    for n in range(12):
        d=f'Издательский дом выпустил {12+n} книг. На субботу запланирован второй тираж. В цехе работает Дарья.'
        for a in [d,d.replace(str(n+12),str(n+123)),d.replace('Дарья','Мария'),
                  'Сведения по поводу числа изданий отсутствуют. Нужен новый договор на публикацию.',
                  'Итог обсуждения.\nВ список внесены три научные статьи. Сбыт продолжится весной.'*(1+n%4),
                  d+' На площади пройдёт симпозиум. У участников закончились пропуска.']:
            rows.append((a,d))
    rows.extend([('📙\r\nРаздел 5 не опубликован.','📙\r\nРаздел 5 опубликован.'),
                 ('Второй отчёт готов. '*180,'Данные собраны. '*260),
                 ('Заявку зарегистрировали.','Вопрос рассмотрен. '*1550),
                 ('Проект планируют утвердить. '*12,'Контракт подписан. '*199),
                 ('Код рейса 64','Код рейса 643.'),('Обращение завершено.','Обращение завершено.')])
    # Revisit several inputs after unrelated calls. No observation from the corpus is used.
    return rows+[rows[j] for j in (0,3,9,5,27,64,1,0)]
def demo(tag):
    assert re.fullmatch('[a-z][a-z0-9]*',tag)
    root=CACHE/'i2'
    assert sha(root/'complete.json')=='d7d05d56443bc5b8fa6347c73ef0cf56429418335bf0df0c47b92a7b93527ae4'
    receipt=read(root/'complete.json')['receipt']
    box=root/'copy-1'
    assert receipt==read(box/'receipt.json')
    assert sha(box/'spanver-0.2.3+rule53.zip')==receipt['zip']
    data=fiction()
    checkcache()
    proof=deps()
    out=CACHE/('smoke'+tag)
    start=once(out/'start.json',dict(script=sha(PROG),worker=WORKER_SHA,utc=now(),package=receipt['zip'],source=proof,
                                    cases=len(data),procedural=digest(data),synthetic=True))
    layout=dict(manifest=sha(box/'base/OOF-SHA256.txt'),fast=sha(box/'base/fast.json'))
    model,r=get_weights('full',{})
    assert r['part']['fast']==layout['fast']
    all_res={};results={}
    for v in VERSIONS:
        base=pathrun.run(box/'base',layout,v,data)
        real=candidate(box,v,data,receipt)
        ref=base.pop('outputs');cur=real.pop('outputs')
        diff=direct_compare(data,ref,cur,receipt['recipe'],model['base'])
        all_res[v]=cur
        results[v]=once(out/(v+'.json'),dict(utc=now(),start=start,raw=base,result=real,checks=diff,actual=digest(cur)))
    outcome=compare_env(all_res)
    print('Parity',once(out/'complete.json',dict(utc=now(),inputs=start,runs=results,comparison=outcome)),outcome,flush=True)
if __name__=='__main__':demo(*sys.argv[1:])
