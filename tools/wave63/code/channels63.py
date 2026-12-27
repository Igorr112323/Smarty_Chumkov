"""Prespecified, post-selection descriptive audit on train. No prediction or tuning."""
import sys,os
def deny(key,args):
    if key.startswith('socket.') and key not in ('socket.__new__','socket.gethostname'):
        raise RuntimeError('No network operations')
sys.addaudithook(deny)
from common63 import *
from continuity63 import source
import re,bisect,collections
from spanver import semantic62 as sem,evidence62 as ev,evaluate as protocol
import ablate63 as ref
from importlib import metadata
SITE=RUN/'publication/layers'
KIT=Path(os.environ['KIT63']).resolve()
FROZEN='77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'
GOLDEN='2a7d2cffe8001eabbe6bdef1d8125d4939acd87fc3b566986aecadb17609fa4f'
TRAIN_B='51f7e562e4c7809e2318b80565e0582a57c5b5f9b2d7b1a046f2956aa121c808'
PIN={'ablate63.py':'02fd6b4a623de3fec82bd98c74573d77560233004216ace6b48b68824e652665',
     'continuity63.py':'88ffe21461d72d9ec8e928a554281be9b79cefd4aa307280b46efc0ac0ba4319',
     'fitS63.py':'e70e1f975711f2d7d60a2721fe133f85d1b49cd7565aafd6c7c8ab0283738e74',
     'trainS63.py':'2c718a58535e08a7d313230efbac3032c3dfd77f55b080495731323a0c4cd001',
     'memory63.py':'f4bb622bd0a9153fbd51d459cdd094c1fca55ce1820de9742a703df7dcf6e1f3',
     'ground63.py':'d035d44b73f68cda396a6e5e8ea58d50dd757465440c404a6cb432e852da4282'}
OTHER={'evidence62.py':'21bff6d6c2b62c035404fe32bdd8c6527897e8ac6c07ab417d1f4ce121117b80',
       'semantic62.py':'7aca141f81e5202d5786ef760b9636eacbf530070fd92f233352b8844c3beb60',
       'evaluate.py':'08912fef0f40206f0d2a62b250d8bde55e6b4f9ef5bd6eb8f7fd41987c0f2a55'}
NAMES=('entropy','doc_mass','cosine')
def register(create=False):
    assert RUN.drive.upper()=='F:' and Path(os.environ['TEMP']).drive.upper()=='F:'
    assert os.environ['HF_HUB_OFFLINE']==os.environ['TRANSFORMERS_OFFLINE']=='1'
    assert sys.version.split()[0]=='3.12.14'
    assert sha(RUN/'frozen.json')==sha(KIT/'evidence/frozen.json')==FROZEN
    assert sha(RUN/'S/ablation/results.json')==sha(KIT/'evidence/S/ablation/results.json')==GOLDEN
    assert sha(RUN/'rubert/train_B1.z')==sha(RUN/'rubert/train_B2.z')==TRAIN_B
    assert all(sha(CODE/n)==h for n,h in PIN.items()) and all(sha(ROOT/'spanver'/n)==h for n,h in OTHER.items())
    assert sha(RUN/'rubert/start.json')=='90e4566e6313e31155bb7c879d6381d6192c250a10f3716bad5689cd2e4f0f6e'
    assert sha(RUN/'rubert/proof.json')=='acc0e129ddce49d7a62c0d1fa5fbbc705a59f5efa76ceb3e59100a73168f7c08'
    assert read(RUN/'rubert/proof.json')['all_equal']
    guide=KIT/'evidence/inputs/guide.json'
    assert sha(guide)=='ef304c9b3525d6e42edfde696fc212e1e50936944908f7e2aaefb55e617c3399'
    ref.check()
    info=read(RUN/'rubert/start.json')
    assert sem.files(Path(os.environ['BERT63']),'B')==info['expected']['hashes']
    assert info['versions']==[metadata.version(p) for p in ('torch','transformers','tokenizers')]
    assert len(info['wheels'])==21
    for key,h in info['wheels'].items():assert sha(Path(os.environ['BDEPS63'])/'wheels'/key)==h
    data=dict(utc=now(),code=sha(Path(__file__)),script=Path(__file__).name,plan=sha(SITE/'plan.md'),src=PIN,
              external=OTHER,freeze=FROZEN,ablation=GOLDEN,inputs=sha(guide),B=TRAIN_B,
              combined=info['expected']['hashes'],versions=info['versions'],wheels=info['wheels'])
    record=SITE/'registration.json'
    if create:assert not record.exists()
    else:assert record.exists()
    lock(record,data)
    return sha(record)

def ratio_counts(pos,neg):
    neg=sorted(neg)
    wins=ties=0
    for z in pos:
        l=bisect.bisect_left(neg,z);h=bisect.bisect_right(neg,z)
        wins+=l;ties+=h-l
    n=len(pos)*len(neg)
    losses=n-ties-wins
    # Independent pass through descending values, counting losses first.
    p=collections.Counter(pos);q=collections.Counter(neg)
    dist=draw=above=0
    for z in sorted(set(p)|set(q),reverse=True):
        dist+=above*p[z]
        draw+=q[z]*p[z]
        above+=q[z]
    assert (dist,draw,n-dist-draw)==(losses,ties,wins)
    return [wins,ties,losses]

def signal(values,labels,indices):
    inside=[0,0,0];pp=[];nn=[]
    records=collections.Counter()
    mean=F()
    for i in indices:
        assert len(values[i])==len(labels[i]) and all(math.isfinite(z) for z in values[i])
        p=[z for z,t in zip(values[i],labels[i],strict=True) if t]
        n=[z for z,t in zip(values[i],labels[i],strict=True) if not t]
        pp+=p;nn+=n
        records['mixed' if p and n else 'positive' if p else 'negative' if n else 'empty']+=1
        row=ratio_counts(p,n)
        if p and n:mean+=F(2*row[0]+row[1],2*sum(row))
        for j in range(3):inside[j]+=row[j]
    tot=ratio_counts(pp,nn)
    between=[u-v for u,v in zip(tot,inside,strict=True)]
    assert min(between)>=0
    assert sum(tot)==len(pp)*len(nn)
    return dict(n=len(indices),positive_tokens=len(pp),negative_tokens=len(nn),
                responses=[records[k] for k in ('mixed','positive','negative','empty')],
                all_pairs=tot,inside=inside,between=between,macro=str(mean/records['mixed']) if records['mixed'] else None)
def channels(v):
    h,d,c=v[:3]
    return [float(h),1.-float(d),1.-float(c)]
def token_info(g):
    pattern=re.compile(r'\S+')
    answer=[];labels=[]
    for r in g:
        a=r['model_output'];z=[(s['start'],s['end']) for s in r['spans']]
        co=protocol.token_positions(a)
        assert co==[(m.start(),m.end()-1) for m in pattern.finditer(a)]
        truth=protocol.covered_tokens(a,z)
        y=[i in truth for i in range(len(co))]
        assert y==[any(x<=lo<=b or x<=hi<=b for x,b in z) for lo,hi in co]
        answer.append(co);labels.append(y)
    assert sum(map(len,answer))==20836 and sum(map(sum,labels))==7498
    return answer,labels

def B_scores(g,coords):
    fixed=read(SITE/'registration.json')
    m=sem.Semantic('B',Path(os.environ['BERT63']),1,expected=fixed['combined'])
    assert m.versions==fixed['versions']
    old=unpack(RUN/'rubert/train_B1.z')
    assert len(old)==len(g)==551
    data=[[] for _ in range(3)]
    stats=collections.Counter({key:0 for key in ('missing_tokens','unmapped_pieces','multi_tokens','overlaps','unknowns')})
    breadth=collections.Counter()
    for i,row in enumerate(g):
        d=row['document_text'];a=row['model_output']
        excerpt=ev.Source(d).retrieve(a)
        p=m.tok.encode(excerpt,add_special_tokens=False)
        batch=m.tok(a,add_special_tokens=False,return_offsets_mapping=True,verbose=False)
        off=batch.offset_mapping
        assert len(off) and len(p) and batch.input_ids==m.tok.encode(a,add_special_tokens=False)
        assert len(off)==len(batch.input_ids)
        stats['answers']+=1;stats['doc_chars']+=len(d);stats['excerpt_chars']+=len(excerpt)
        stats['retrieval_changed']+=int(d!=excerpt);stats['retrieval_shorter']+=int(len(excerpt)<len(d))
        stats['source_cut']+=int(len(p)>192)
        stats['source_pieces']+=len(p);stats['source_used']+=min(len(p),192)
        stats['answer_pieces']+=len(off);stats['answer_tokens']+=len(coords[i])
        stats['long_answers']+=int(len(off)>124)
        stats['windows']+=(len(off)+123)//124
        stats['unknowns']+=batch.input_ids.count(m.tok.unk_token_id)
        scores=m.score(excerpt,a)
        assert len(scores)==3 and all(len(layer)==len(off) for layer in scores)
        summary=[[item for vec in zip(*layer) for item in ev.series(vec)] for layer in scores]
        assert jbytes(summary)==jbytes(old[i][0])
        stats['exact_summaries']+=1
        groups=[[] for _ in coords[i]]
        for j,(a0,a1) in enumerate(off):
            assert 0<=a0<a1<=len(a)
            hits=[u for u,(s,t) in enumerate(coords[i]) if a0<=t and s<a1]
            stats['unmapped_pieces']+=int(not hits)
            stats['overlaps']+=max(0,len(hits)-1)
            for u in hits:groups[u].append(j)
        for ids in groups:breadth[len(ids)]+=1
        stats['missing_tokens']+=sum(not ids for ids in groups)
        stats['multi_tokens']+=sum(len(ids)>1 for ids in groups)
        if stats['missing_tokens'] or stats['unmapped_pieces']:raise ValueError('Coverage requires inspection of totals only')
        for h,layer in enumerate(scores):
            data[h].append([channels([sum(layer[t][j] for t in ids)/len(ids) for j in range(3)]) for ids in groups])
        if i%100==0:print('B fixed summaries confirmed',i+1,now(),flush=True)
    assert sum(breadth.values())==stats['answer_tokens']==20836
    assert sum(a*b for a,b in breadth.items())==stats['answer_pieces']+stats['overlaps']
    return data,dict(stats),{str(j):n for j,n in sorted(breadth.items())}

def S_scores(g,coords,sch,f,docs):
    mats=[[None]*len(g) for _ in range(3)]
    stamps=[]
    for k in range(5):
        tr,_,idx=role(f,k)
        info=ref.load(sch+str(k))
        assert digest(tr)==info['index']
        stamps.append([digest(info['theta'][:j+10]) for j in range(3)])
        for h in range(3):
            weights=info['theta'][:10+h]
            acts=ref.activation(g,docs,idx,weights)
            for i in idx:
                spans=[tuple(co) for _,b,_,_ in docs[i] for co in b['coords']]
                assert spans==coords[i] and mats[h][i] is None
                mats[h][i]=[channels(v) for block in acts[i] for v in block]
    for m in mats:assert all(vec is not None for vec in m)
    cosine=[[[v[2] for v in obs] for obs in h] for h in mats]
    assert cosine[0]==cosine[1]==cosine[2]
    return mats,stamps
def run(tag):
    assert re.fullmatch('layers63-[a-z0-9]{1,12}',tag)
    dest=RUN.parent/tag
    assert not dest.exists()
    reg=register()
    dest.mkdir()
    lock(dest/'start.json',dict(utc=now(),registration=reg,freeze=FROZEN,code=sha(Path(__file__)),tag=tag))
    g,_,_,splits,groups,rec=source()
    assert len(g)==551 and len(groups)==533
    co,labels=token_info(g)
    B,stats,breadth=B_scores(g,co)
    docs=ref.prepare(g)
    reference=read(RUN/'S/ablation/results.json')['metrics']
    output=[];weights={}
    for sch,f in splits.items():
        S,weights[sch]=S_scores(g,co,sch,f,docs)
        for model,mat in [('S',S),('B',B)]:
            for depth,layer in enumerate(mat,1):
                anchor=reference[sch+'.T.'+str(depth)]['attention']
                for col,key in enumerate(NAMES):
                    vals=[[obs[col] for obs in row] for row in layer]
                    for ix in range(6):
                        inds=role(f,ix)[2] if ix<5 else range(len(g))
                        part=signal(vals,labels,inds)
                        if model=='S':
                            d=(anchor['folds'][ix] if ix<5 else anchor['total'])['channels'][key]
                            w,t,l=part['all_pairs']
                            assert 2*w+t==d['auc_numerator'] and 2*(w+t+l)==d['auc_denominator']
                        output.append(dict(scheme=sch,model=model,layer=depth,signal=key,
                             fold=str(ix) if ix<5 else 'all',**part))
        print('signals',sch,len(output),now(),flush=True)
    assert len(output)==216
    result=dict(utc=now(),start=sha(dest/'start.json'),val_calls=0,protected_access=False,
         selection=False,scheme=rec['schemes'],stats=stats,pieces=breadth,pairs=551,components=533,fit=weights,
         numeric=digest(output),results=output)
    lock(dest/'report.json',result)
    print('All retained',stats,'SHA256',sha(dest/'report.json'),now(),flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    if sys.argv[1]=='register':print('Preregistered',register(True))
    else:run(sys.argv[1])
