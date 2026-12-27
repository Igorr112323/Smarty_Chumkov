"""Recover fold models by training, and refit twice for shipping. Never score validation here."""
from common63 import *
from continuity63 import source
from functools import lru_cache
import ground63 as base
import fitA63 as A, fitB63 as B, fitC63 as C, fitD63 as D, fitE63 as E
import fitH63 as H, fitJ63 as J, fitK63 as K
from admission63 import admission

FACTORY=RUN/'factory'
PLAN='26831257b41628f839b7c43fe31c2550e221a6769645463a6a186dd7911a9136'
STAGES='ABCDEHJK'
def restore(stage,x):
    if stage=='E':
        x={float(kk):v for kk,v in x.items()}
        for m in x.values():
            for key in ('W','S'):
                for head in m[key]:head[-1]={int(k):v for k,v in head[-1].items()}
    return x
def readmodel(stage,key,where=FACTORY):
    p=where/key/(stage+'.z')
    proof=read(p.with_suffix('.json'))
    assert sha(p)==proof['archive']
    model=restore(stage,unpack(p))
    assert digest(model)==proof['weights'],(stage,key)
    return model
def keep(stage,key,model,rec,ref,pairs):
    path=FACTORY/key/(stage+'.z')
    if ref is not None:
        for label,item in rec.items():
            assert jbytes(item)==jbytes(ref[label]),(stage,key,label)
    path.parent.mkdir(parents=True,exist_ok=True)
    val=zlib.compress(jbytes(model),6)
    if path.exists():assert path.read_bytes()==val,(stage,key,'repeat')
    else:
        with path.open('xb') as f:
            f.write(val);f.flush();os.fsync(f.fileno())
    info=dict(stage=stage,key=key,utc=now(),archive=sha(path),weights=digest(model),parameters_bytes=len(jbytes(model)),
              bases=digest(pairs),origin=digest(ref) if ref is not None else 'full-refit',receipt=rec)
    lock(path.with_suffix('.json'),info)
    again=readmodel(stage,key)
    assert jbytes(again)==jbytes(model)
    print('export',key,stage,info['weights'][:18],len(val),now(),flush=True)

class Factory:
    def __init__(self):
        assert plan('export')==PLAN
        self.g,self.v,self.t,self.splits,self.groups,self.rec=source()
        self.order={}
        self.receipts={}
        hashes={}
        for stage in STAGES:
            b=RUN/stage
            start=read(b/'start.json')
            assert plan(stage)==start['plan']
            assert all(sha(CODE/f)==h for f,h in start['files'].items())
            freeze=read(b/'lock.json')
            assert freeze['start']==sha(b/'start.json') and freeze['training']==sha(b/'training.json')
            assert read(b/'results.json')['lock']==sha(b/'lock.json')
            meta=read(b/'training.json')
            assert meta['schemes']==self.rec['schemes']
            self.receipts[stage]=meta['training']
            hashes[stage]=sha(b/'training.json')
        lock(FACTORY/'start.json',dict(utc=now(),plan=PLAN,source=sha(Path(__file__)),training=hashes,
                registry=digest(self.rec),folds=self.rec['schemes'],stages=STAGES))
        for s,f in self.splits.items():
            for k in range(5):
                ix,c,o=role(f,k)
                self.order[s+str(k)]=(ix,s,k)
        for key in ('full','repeat'):self.order[key]=(list(range(len(self.g))),'full',0)
    @lru_cache(None)
    def docs(self):return B.prepare_all(self.g)
    @lru_cache(None)
    def lexical(self):
        blocks,sparse,truth=E.prepare(self.g)
        assert digest(blocks)==digest(self.docs()[0])
        return sparse,truth
    @lru_cache(None)
    def chain(self):
        samples=H.prepare(self.g)
        return samples,J.truth(self.g,samples)
    def train(self,key,st):
        ix,s,k=self.order[key]
        g=self.g
        if st!='A':old=readmodel('A',key);theta=old['theta']
        if s=='full':
            if st=='A':return A.full(g)
            return globals()[st].full(g,old)
        if st=='A':return A.fit(self.docs()[0],ix,g)
        if st=='B':
            model,receipt=B.fit(g,ix,*self.docs(),theta)
            model['E']=old['E']
            return model,receipt
        if st=='C':return C.fit(ix,C.inputs(g,self.docs()[0],theta),self.lexical()[1],theta)
        if st=='D':
            blocks=self.docs()[0]
            return D.fit(g,blocks,D.inputs(g,blocks,theta),ix,theta)
        if st=='E':return E.fit(ix,C.inputs(g,self.docs()[0],theta),*self.lexical(),theta)
        if st=='H':
            samples,_=self.chain()
            return H.fit(g,samples,H.design(samples,theta),ix,theta)
        if st=='J':
            samples,labels=self.chain()
            return J.fit(J.design(samples,theta),labels,ix,theta)
        if st=='K':
            rows,meta=admission(g,self.v,self.t,ix,s,k)
            return K.fit(rows,meta,theta)
        raise KeyError(st)
    def run(self,tasks=STAGES):
        for stage in tasks:
            for key,(ix,s,k) in self.order.items():
                receipt=None if s=='full' else self.receipts[stage][key]
                path=FACTORY/key/(stage+'.json')
                if path.exists():
                    model=readmodel(stage,key)
                    meta=read(path)
                    assert meta['origin']==(digest(receipt) if receipt is not None else 'full-refit')
                    assert meta['bases']==digest(ix)
                else:
                    model,proof=self.train(key,stage)
                    keep(stage,key,model,proof,receipt,ix)
                if key=='repeat':
                    old=FACTORY/'full'/(stage+'.json')
                    assert jbytes(readmodel(stage,'full'))==jbytes(model)
                    assert read(old)['receipt']==read(path)['receipt']
                    assert read(old)['archive']==read(path)['archive']
            lock(FACTORY/(stage+'.json'),dict(utc=now(),stage=stage,full_repeat_exact=True,total_fits=len(self.order),
                 reports={k:sha(FACTORY/k/(stage+'.json')) for k in self.order}))
        if all((FACTORY/(stage+'.json')).exists() for stage in STAGES):
            lock(FACTORY/'ready.json',dict(utc=now(),start=sha(FACTORY/'start.json'),
                 training={stage:sha(FACTORY/(stage+'.json')) for stage in STAGES}))
            print('ready',sha(FACTORY/'ready.json'),now(),flush=True)
if __name__=='__main__':Factory().run(sys.argv[1] if len(sys.argv)>1 else STAGES)
