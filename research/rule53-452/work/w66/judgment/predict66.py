"""Frozen forward pass. Each input is processed in isolation."""
import os,sys,hashlib,json,math
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
E=P.parent/'nli'
def chk(p,h):
    assert p.resolve()==p and hashlib.sha256(p.read_bytes()).hexdigest()==h
chk(P/'plan.md','b1a47d45cf127b350b75a02be8340bd011844afe640a93c33ae0ef9ad81cb003')
chk(P/'claim66.py','9664615e80e29c1acf399ca903a8a2fcba2de8373bac67514f7e0738fc027c1d')
chk(E/'engine66b.py','10db84f69a2947f49702ad1fe261252f46a1b69af87809bd8c05fd19eeeb9fa3')
sys.path[:0]=[str(P),str(E)]
import engine66b as base
import claim66 as cl
assert Path(cl.__file__)==P/'claim66.py'and Path(base.__file__)==E/'engine66b.py'
def take(ids,n):
    if len(ids)<=n:return ids
    m=(n+1)//2
    return ids[:m]+ids[-(n-m):]
class Forward:
    def __init__(self,which):
        self.e=e=base.Engine(which)
        sample=e.tok.encode('Маршрут открыт.','Маршрут закрыт.')
        s=sample.sequence_ids
        f=s.index(0);g=len(s)-s[::-1].index(0)
        a=s.index(1);b=len(s)-s[::-1].index(1)
        self.head,self.mid,self.tail=sample.ids[:f],sample.ids[g:a],sample.ids[b:]
        assert len(self.head+self.mid+self.tail)==e.special
    def row(self,x,y,stat):
        e=self.e
        words=e.tok.encode(y,add_special_tokens=False).ids
        claim=take(words,128)
        doc=e.tok.encode(x,add_special_tokens=False).ids
        body=take(doc,320-e.special-len(claim))
        s=tuple(self.head+body+self.mid+claim+self.tail)
        assert 0<len(s)<=320
        stat['claim_trim']+=len(claim)<len(words)
        stat['doc_trim']+=len(body)<len(doc)
        if len(claim)==len(words) and len(body)==len(doc):
            assert tuple(e.tok.encode(x,y).ids)==s
            stat['equal_ids']+=1
        return s
    def output(self,a,d,stat):
        layers=cl.layers(a,d)
        stat['total']+=1
        if not layers:stat['fallback']+=1;return []
        stat['units']+=len(layers)-1
        stat['positions']+=3*len(layers)
        ids=[[self.row(f,c,stat)for f in facts]for (l,h),c,facts,x in layers]
        unique=sorted(dict.fromkeys(v for row in ids for v in row),key=len)
        stat['unique']+=len(unique)
        stat['pieces']+=sum(map(len,unique))
        mapped={}
        for i in range(0,len(unique),8):
            batch=unique[i:i+8]
            stat['forward_calls']+=1
            stat['padded_pieces']+=len(batch)*max(map(len,batch))
            vec=self.e.logits(batch).tolist()
            for v,r in zip(batch,vec,strict=True):
                assert len(r)==3 and all(math.isfinite(x)for x in r)
                mapped[v]=r
        return [[l,h,x,[mapped[v]for v in row]]for ((l,h),c,facts,x),row in zip(layers,ids,strict=True)]
    def sentinel(self):
        a='С понедельника музей работает. Пять картин хранятся в фонде.\nВ субботу музей закрыт.'
        d='В субботу вход закрыт. С понедельника музей снова работает. В фонде пять картин.'
        q=Counter()
        m=self.output(a,d,q)
        assert len(m)==4 and len(m[0][2])==69 and self.output(a,d,Counter())==m
        assert self.output(a*200,d,q)==[]and self.output(a,' ',q)==[]
        p='Музей '+('тест '+ 'свидетельство ')*120+'закрыт.'
        long=self.row(p,p,q)
        assert len(long)==320 and q['claim_trim']and q['doc_trim']and q['equal_ids']>0
        assert len(self.e.logits([long]).tolist()[0])==3
        many=cl.layers('Три пункта. '*100,d)
        assert len(many)==17
        return dict(shapes=True,reproducible=True,long320=True,test=q)
def reply(x):
    sys.stdout.buffer.write(base.enc(x)+b'\n');sys.stdout.buffer.flush()
def main():
    assert len(sys.argv)==2 and sys.argv[1]in ('mini','mnli')
    obj=Forward(sys.argv[1])
    reply(dict(model=obj.e.details,selftest=obj.sentinel()))
    for buf in sys.stdin.buffer:
        inputs=json.loads(buf)
        assert type(inputs)==list and 1<=len(inputs)<=25
        assert all(type(r)is list and len(r)==2 and all(type(x)is str for x in r)for r in inputs)
        stat=Counter()
        out=[obj.output(a,d,stat)for a,d in inputs]
        reply(dict(stats=stat,items=out))
if __name__=='__main__':main()
