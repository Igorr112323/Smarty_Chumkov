"""Check all aggregate signal comparisons against protocol totals and earlier runs."""
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import read,filehash,digest,csvbytes
from datetime import datetime
time_key=datetime.fromisoformat
from fractions import Fraction as F
REG='6a956ba19e4584432bebfe7c13c63e71ecad2306406230a1d039c1b1bf5dc804'
KEYS=('entropy','doc_mass','cosine')
OUTCOMES=('all_pairs','inside','between')
def auc(t):
    w,e,l=t
    return F(2*w+e,2*(w+e+l)) if sum(t) else ''
def check(ev,src,site,start):
    registration=site/'registration.json'
    assert filehash(registration)==REG
    config=read(registration)
    assert config['plan']==filehash(site/'plan.md')
    assert config['code']==filehash(src/'code'/config['script'])
    for n,h in config['src'].items():assert filehash(src/'code'/n)==h
    assert config['inputs']==filehash(ev/'inputs/guide.json')
    assert config['freeze']==filehash(ev/'frozen.json')
    guide=read(ev/'inputs/guide.json')
    assert guide['hashes']['rubert/train_B1.z']['sha256']==config['B']
    previous=read(ev/'inputs/encoders.json')['records']['train_B']
    assert config['combined']==previous['hashes'] and config['versions']==previous['versions']
    assert previous['source']==config['external']['evidence62.py'] and previous['encoder']==config['external']['semantic62.py']
    assert config['ablation']==filehash(ev/'S/ablation/results.json')
    stats=read(ev/'audit/open.json')
    old=read(ev/'S/ablation/results.json')['metrics']
    entry=read(start/'start.json')
    assert entry['registration']==REG and entry['code']==config['code'] and entry['freeze']==config['freeze']
    current=read(start/'report.json')
    assert current['start']==filehash(start/'start.json')
    assert not any(current[key] for key in ('selection','val_calls','protected_access'))
    assert time_key(config['utc'])<time_key(entry['utc'])<time_key(current['utc'])
    assert current['scheme']==stats['schemes']
    assert current['pairs']==551 and current['components']==533
    details=current['stats']
    assert details['answers']==details['exact_summaries']==551
    assert details['source_used']<=min(192*551,details['source_pieces'])
    assert details['source_cut']<=551 and details['long_answers']<=551
    assert details['windows']>=details['long_answers']+details['answers']
    counts={int(k):v for k,v in current['pieces'].items()}
    assert all(k>0 and n>0 for k,n in counts.items())
    assert sum(counts.values())==details['answer_tokens']==20836
    assert sum(k*n for k,n in counts.items())==details['answer_pieces']+details['overlaps']
    assert sum(n for k,n in counts.items() if k>1)==details['multi_tokens']
    assert details['unmapped_pieces']==details['missing_tokens']==0
    rows=current['results']
    assert len(rows)==216 and digest(rows)==current['numeric']
    ordered=[]
    table={}
    facets=('scheme','model','layer','signal','fold')
    def numbers(x):
        return tuple([x['n'],x['positive_tokens'],x['negative_tokens'],*x['responses'],*x['inside']])
    for z in rows:
        key=tuple(z[i] for i in facets)
        assert key not in table
        table[key]=z
        sch,model,h,ch,ix=key
        j=int(ix) if ix!='all' else None
        assert sum(z['responses'])==z['n']==(stats['schemes'][sch]['sizes'][j] if j is not None else 551)
        assert all(int(n)==n and n>=0 for n in numbers(z))
        a,b=z['positive_tokens'],z['negative_tokens']
        assert sum(z['all_pairs'])==a*b
        assert all(w==u+v and min(u,v)>=0 for w,u,v in zip(z['all_pairs'],z['inside'],z['between'],strict=True))
        anchor=old[sch+'.T.'+str(h)]
        assert [x['theta'] for x in anchor['fit']]==[current['fit'][sch][l][h-1] for l in range(5)]
        label=anchor['attention']['total'] if ix=='all' else anchor['attention']['folds'][j]
        assert a==label['token_positives'] and b==label['token_negatives']
        if model=='S':
            u=label['channels'][ch]
            w,e,l=z['all_pairs']
            assert (2*w+e,2*(w+e+l))==(u['auc_numerator'],u['auc_denominator'])
        f=dict(zip(facets,key))
        m,p,n,empty=z['responses']
        f.update(answers=z['n'],mixed=m,positive_only=p,negative_only=n,empty=empty,positive_tokens=a,negative_tokens=b)
        for part in OUTCOMES:
            w,t,l=z[part]
            for name,value in zip(('wins','ties','losses','numerator','denominator','auc'),(w,t,l,2*w+t,2*(w+t+l),auc(z[part])),strict=True):
                f[part+'_'+name]=value
        f['macro_inside']=z['macro'] or ''
        if m:assert 0<=F(z['macro'])<=1
        else:assert z['macro'] is None
        ordered.append(f)
    strip=lambda z:{k:v for k,v in z.items() if k not in facets}
    for s,mod,h,name in itertools.product(('v7','gkf'),('B','S'),(1,2,3),KEYS):
        key=s,mod,h,name
        folds=[table[key+(str(n),)] for n in range(5)]
        whole=table[key+('all',)]
        assert numbers(whole)==tuple(sum(col) for col in zip(*(numbers(v) for v in folds),strict=True))
        assert numbers(whole)[1:3]==(7498,13338)
        assert whole['responses'][0]
        macro=sum(F(x['macro'] or '0')*x['responses'][0] for x in folds)
        assert macro==F(whole['macro'])*whole['responses'][0]
        if mod=='B':
            assert strip(whole)==strip(table['v7',mod,h,name,'all'])
        if mod=='S' and name=='cosine':
            for x in folds+[whole]:assert strip(x)==strip(table[s,mod,1,name,x['fold']])
    return {'layers.csv':ordered,'layers-inputs.csv':[dict(details,extra_windows=details['windows']-551)],
            'layers-pieces.csv':[dict(pieces=k,tokens=n) for k,n in sorted(counts.items())]}
def signals(ev,src):
    return check(ev,src,ev/'layers',ev/'layers')
def prepare(mode):
    from collect63 import w,ev,copy,put,k
    site=w/'publication/layers'
    folder=w.parent/'layers63-01'
    data=check(ev,w,site,folder)
    for n,x in data.items():print(n,len(x))
    h=filehash(folder/'report.json')
    print('Confirmed aggregate ranks, report',h)
    if mode=='install':
        for base,files in [(site,['registration.json','plan.md']),(folder,['start.json','report.json'])]:
            for f in files:copy(base/f,ev/'layers'/f)
        assert signals(ev,w)==data
        for n,x in data.items():put(k/'tables'/n,csvbytes(x))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['audit'],['install'])
    prepare(sys.argv[1])
