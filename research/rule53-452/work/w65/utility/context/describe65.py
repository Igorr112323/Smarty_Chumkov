"""Summarize frozen A channels. No training, decision output, validation corpus access or call to a predictor."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parents[1]))
sys.path.insert(0,str(H.parent))
from start65 import *
import report65 as stats
from fractions import Fraction as R
import subprocess,math
FIELDS=('attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass')
POLARITY=(1,-1,-1,1,-1)
ANCHOR=U/'package/proof/vsl1'
PROOF='bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc'
HISTORY='190671432cc5990bd91c66087b55e609531ad887ae1b655aa31d082ebb326956'
CHECKS=H/'registration.json'
assert H==U/'utility/context'
def guards():
    assert stats.guard()['self']=='86c5d60721ab69fd63d4fe27f43ff7a482f63fd6dc5fe71c24b1c152964607e0'
    assert sha(H/'plan.md')=='e5f0cac5f381092ae0533b28643ce00dbd339b1e32e31686cc488a407f392c45'
    assert sha(U/'vessel/a1/complete.json')==PROOF and sha(ANCHOR/'start.json')==HISTORY
    return dict(inputs={k.name:sha(k)for k in (H/'plan.md',H/'extract65.py',Path(__file__).resolve())},
                tools=stats.guard(),source=PROOF,course=HISTORY,fields=list(FIELDS),direction=list(POLARITY))
def features(box,rc,pairs):
    assert box.resolve()==box and U/'package' in box.parents
    assert sha(box/'receipt.json')==rc
    desc=read(box/'receipt.json')
    assert sha(box/'spanver-0.2.3+rule53.zip')==desc['zip'] and sha(box/'members.json')==desc['members']
    for k,h in read(box/'members.json').items():assert sha(box/'expanded'/k)==h
    worker=[sys.executable,'-I','-B','-S','-X','utf8',str(H/'extract65.py'),desc['manifest']]
    data=subprocess.run(worker,cwd=box/'expanded',input=zlib.compress(jbytes(pairs)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=240)
    if data.returncode or data.stderr:
        if desc['recipe']['method']=='rule53-shift-720':print(data.stderr.decode('utf-8')[-550:])
        raise RuntimeError('extraction',data.returncode,hashlib.sha256(data.stderr).hexdigest())
    raw=json.loads(zlib.decompress(data.stdout))
    assert raw['code']==desc['recipe']['method'] and len(raw['signals'])==len(pairs)
    return raw['signals'],dict(zip=desc['zip'],receipt=rc,theta=raw['theta'],model=desc['recipe']['raw_context'],source=desc['recipe']['context_fit'])
def prep():
    spec=guards()
    mock='3e3637f10e368cd7ff7015c656a8bfc6ba62ea8e69d2343fbb43fbc94c538927'
    a=[('Оплату примут 18 февраля.','Оплату примут 7 мая.'),('Пуск 15,3 кг.  Принять?','Пуск 15,3 кг.  Принять?'),
       ('Точки … в строке \t♣ •','... Термин ...'),('Ёж в лесу.\nКот дома.','Ёж в саду.\nПёс дома.')]
    x,d=features(U/'package/integrated/i8a/copy-1',mock,a)
    assert sum(map(len,x))==sum(len(i.split())for i,j in a)
    print('Synthetic tests',len(x),sum(map(len,x)),'entry',once(CHECKS,dict(utc=now(),inputs=spec,demo=d,checks=len(x),train_used=False)))
def describe(x,parts,selected):
    summaries=[];intra=[];checks=[]
    for s in ('v7','gkf'):
        group=x[s]
        assert len(group)==551 and all(group.values())
        data=selected[s+'.T']
        for fold in list(range(5))+['micro']:
            ids=parts[s+str(fold)] if fold!='micro' else list(range(551))
            raw=data['folds'][fold] if fold!='micro' else data['total']
            assert raw[16]+raw[17]+raw[18]+raw[19]==len(ids)
            for index,(name,direction)in enumerate(zip(FIELDS,POLARITY,strict=True)):
                good=[];bad=[];w=e=l=mixed=0
                for i in ids:
                    p=[row[index]for label,row in group[i]if label]
                    n=[row[index]for label,row in group[i]if not label]
                    good.extend(p);bad.extend(n)
                    if fold=='micro'and p and n:
                        a,b,c=stats.counts([v*direction for v in p],[v*direction for v in n])
                        w+=a;e+=b;l+=c;mixed+=1
                assert (len(good),len(bad))==(raw[12]+raw[14],raw[13]+raw[15])
                if fold=='micro':
                    assert (len(good),len(bad))==(7498,13338)
                    intra.append(dict(scheme=s,feature=name,direction=direction,pairs=mixed,wins=w,ties=e,losses=l,comparisons=w+e+l,auc=stats.auc(w,e,l)))
                a,b,c=stats.counts([v*direction for v in good],[v*direction for v in bad])
                mp,mn,r=stats.stat(good,bad)
                summaries.append(dict(scheme=s,fold=fold,pairs=len(ids),feature=name,direction=direction,positive=len(good),negative=len(bad),
                      mean_positive=mp,mean_negative=mn,gap_signed=(mp-mn)*direction,r_point_biserial=r,
                      wins=a,ties=b,losses=c,auc=stats.auc(a,b,c)))
    return summaries,intra
def run(reg,release,transfer):
    checks=guards()
    assert sha(CHECKS)==reg and read(CHECKS)['inputs']==checks
    assert sha(U/'qualification/release.json')==release
    seal=read(U/'qualification/release.json')
    assert seal['transfer']==sha(ANCHOR/'complete.json')==transfer and seal['closed']==PROOF
    proof=read(ANCHOR/'complete.json')
    assert proof['comparisons']==80 and proof['integrated']==8816 and proof['source']==HISTORY
    methods=read(U/'vessel/a1/complete.json')['methods'][seal['method']]
    a=registered()
    auth=dict(fixed=release,registration=reg,source=transfer,train=a['training'],schemes=a['schemes'])
    start=once(H/'start.json',dict(utc=now(),auth=auth))
    g,_,folds,groups,meta=train_only()
    parts={};observed={'v7':{},'gkf':{}};receipts={}
    for label in FOLDNAMES:
        s,k=label[:-1],int(label[-1])
        f=ANCHOR/label
        assert sha(f/'complete.json')==proof['folds'][label]
        done=read(f/'complete.json')
        assert sha(f/'start.json')==done['start']
        mark=read(f/'start.json')
        assert mark['label']==label and mark['indices']['fixed']==2 and mark['launch']==HISTORY
        A,C,T=role(folds[s],k);parts[label]=T
        assert list(map(len,(A,C,T)))==mark['counts'] and not set(A+C).intersection(T)
        assert not set(T).intersection(observed[s])
        assert sha(f/'3.12.14.json')==done['reports']['3.12.14']
        trial=read(f/'3.12.14.json')['modes']['fixed']
        receipt=read(f/'fixed/receipt.json')
        assert receipt['recipe']['fold']==label and receipt['recipe']['method']==seal['method']=='rule53-vessel-2'
        assert trial['counts']['T']==methods[s+'.T']['details'][k] and trial['zip']==receipt['zip']
        pairs=[(g[i]['model_output'],g[i]['document_text'])for i in T]
        seq,receipt=features(f/'fixed',trial['artifact'],pairs)
        receipts[label]=receipt
        for i,toks in zip(T,seq,strict=True):
            entry=g[i];row=[]
            for m,(l,r,z) in zip(re.finditer(r'\S+',entry['model_output']),toks,strict=True):
                assert (l,r)==(m.start(),m.end()-1)
                label1=any(y['start']<=l<=y['end'] or y['start']<=r<=y['end'] for y in entry['spans'])
                row.append((label1,z))
            observed[s][i]=row
        print('Verified feature vectors',label,len(T),sum(map(len,seq)),flush=True)
    rows,intra=describe(observed,parts,methods)
    assert len(rows)==60 and len(intra)==10 and guards()==checks
    path=O/'utility/context'
    path.mkdir(parents=True,exist_ok=False)
    hashes={}
    for name,values in (('stats.csv',rows),('within.csv',intra)):
        blob=stats.table(values);p=path/name
        with p.open('xb')as fd:fd.write(blob);fd.flush();os.fsync(fd.fileno())
        hashes[name]=sha(p)
    evidence=dict(utc=now(),start=start,bindings=auth,receipts=receipts,hashes=hashes,fields=FIELDS,directions=POLARITY,
       tokens_per_scheme=20836,channels_checked=20836*5*2,no_changes=True,decisions=False,train_only=True)
    print('Complete',once(H/'complete.json',evidence))
if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prep()
    else:
        assert sys.argv[1]=='describe'and len(sys.argv)==5
        run(*sys.argv[2:])
