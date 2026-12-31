"""Find the exact difference between immutable diagnostic fingerprints on invented fixtures."""
import hashlib,json,math,sys,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def child():
    import probe38d as p
    assert p.KIND=='standard'
    obj=p.p._linked_plugin64()
    rec=collections.Counter()
    cases=p.cases()
    h=hashlib.sha256()
    saved=[]
    labels={9:('features','first','second','shift','gate','gnew','w','possible','keep'),
        1:('matrix',),4:('record','order','choice_gate','choice'),
        6:('spans','events','channels','after','notes','public')}
    class Capture:
        def update(self,binary):
            h.update(binary)
            values=json.loads(binary)
            assert p.freeze(values)==binary
            saved.append([ix,dict(zip(labels[len(values)],values,strict=True))])
    sink=Capture()
    for ix,(answer,doc) in enumerate(cases):
        p.check_one(ix,answer,doc,p.full,p.model,rec,sink)
        if ix<35 or ix>=len(cases)-53:p.verify_locator(answer,doc,p.full,p.model,obj,rec,sink)
    for j,(ans,doc,f,m) in enumerate(p.artificials(cases[-36:])):
        ix=len(cases)+j
        p.check_one(j,ans,doc,f,m,rec,sink,True)
        p.verify_locator(ans,doc,f,m,obj,rec,sink)
    print(json.dumps([h.hexdigest(),saved],separators=(',',':')))
def main(tag):
    import test38d as t
    limits=t.task_limits()
    folder=HERE/'audit-diagnostic/L38'
    pointer=json.loads(t.b.read(HERE/'first/L38/selected.json'))
    area=HERE/pointer['path']
    assert t.b.shafile(area/t.b.PACKED)==t.BUNDLES['L38'][1]
    assert t.b.shafile(HERE/'probe38d.py')=='45598bbdb783e62ba6a48308daa4ededd53e985e33396e9cbe4abc1dafd6e630'
    proof={};old={};logs={}
    for version,py in t.b.CPYTHONS.items():
        for kind in ('standard','portable'):
            p=folder/('cp'+version.replace('.','')+'-'+kind+'.json')
            old[p.name]=t.b.shafile(p)
            item=json.loads(t.b.read(p))
            assert not item['public_pass'] and not item['cli']['public_pass']
            assert proof.setdefault(version,item['sha'])==item['sha']
        result,rows=t.run(py,area/'app',[str(Path(__file__).resolve()),'child'])
        assert result==proof[version]
        logs[version]=rows
        print('Reproduced',version,result,flush=True)
    a,b=logs.values()
    summary=collections.Counter()
    changed=collections.Counter()
    records=[]
    def number(v):return dict(type=type(v).__name__,v=v,hex=v.hex() if type(v)is float else None)
    def compare(path,x,y):
        if isinstance(x,dict) and isinstance(y,dict):
            assert x.keys()==y.keys()
            for k in x:compare([*path,k],x[k],y[k])
        elif isinstance(x,list) and isinstance(y,list):
            assert len(x)==len(y)
            for i,(u,v) in enumerate(zip(x,y,strict=True)):compare([*path,i],u,v)
        else:
            summary[path[1]]+=1
            if type(x)==type(y) and repr(x)==repr(y):return
            records.append(dict(path=path,cp310=number(x),cp312=number(y)))
            changed[path[1]]+=1
    for (i,m),(j,n) in zip(a,b,strict=True):
        assert i==j
        compare([i],m,n)
    assert bool(records)==(len(set(proof.values()))>1)
    info=dict(scripts=t.b.shafile(Path(__file__)),plans=t.b.shafile(HERE/'delta.md'),abi=proof,
        reports=old,equal=not records,accepted=False,checked=summary,changed=changed,records=records,job=limits())
    dest=HERE/tag/'differences.json'
    t.b.write(dest,t.b.receipt(info))
    print('Differences',t.b.shafile(dest),summary,changed,records[:3])
if __name__=='__main__':
    if sys.argv[1]=='child':child()
    else:main(sys.argv[1])
