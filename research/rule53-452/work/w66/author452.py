"""Full frozen product on two invented batteries. Never use for a claim about M7."""
from control66 import *
pin(R/'execution66.py','0fe3adf6b998620417da5851c17d2a6f1d0ba89df80228576c15c407239788b3')
import execution66 as exe
pin(R/'qa/approval452.py','aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343')
from qa import approval452 as qa
assert Path(qa.__file__)==R/'qa/approval452.py'

import subprocess
pin(R/'verifyorder66.py','6e0e4501da71e7c9ed52e9e9db55637d6718c6ac7ba74b0580f47fb3831e390b')
import verifyorder66 as ordertest
def approval(tag,sig):
    tool=pin(R/'qa/bind452.py','736edb6b6e683f7add2ae8a0c533ff1e442b7c758e6fd685cced48ca233e50de')
    assert tag=='a2'and re.fullmatch('[a-f0-9]{64}',sig)
    p=subprocess.run([sys.executable,'-I','-S','-B','-X','utf8',str(tool),tag,sig],capture_output=True,
           check=True,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
    assert not p.stderr
    q,box,rec,index,exe,native=json.loads(p.stdout)
    assert Path(box)==R/'shipment/full/p2/1'and Path(exe)==R/'native/run-ord1/spanver-0.2.3.exe'
    assert read(R/'qa/a2/input.json',sig)==q
    return q,Path(box),rec,index,Path(exe),native
def parity(rows,inp,prior):
    d=ordertest.order
    weights=read(d.D/'weights/full0.json',read(d.D/'full.json')['weights'])['weights']
    point=ordertest.mk.OPTION
    counts=collections.Counter()
    for entry,(a,doc),old in zip(rows,inp,prior,strict=True):
        pair=dict(model_output=a,document_text=doc)
        anchors={'O':old['O'],'V':old['V']}
        features=d.alg.seg.encode(a,doc)
        if features is None:
            head=old['V'];proof=None
        else:
            proof=d.alg.relation.resolve(a,doc)
            head=[]if d.st.is_literal(pair)else d.alg.seg.decode(features,weights,point,anchors)
        independent=d.alg.standalone(pair,anchors,weights,point)
        for name,value in [('head',head),('relation',proof),('output',independent)]:
            counts[name]+=int(entry[name]==value)
        for name in ('raw','O','V','means','path','count','share'):
            counts['origin.'+name]+=int(entry[name]==old[name])
    return dict(counts)
def inputs():
    one,two,guards=exe.synthetic()
    inp=[[p['model_output'],p['document_text']]for p in one+two]+guards
    assert (len(one),len(two),len(guards),len(inp))==(66,125,54,245)
    return one,two,inp
def scored(rows,one,two):
    out={}
    for name,records,y in [('design',rows[:66],one),('transfer',rows[66:191],two)]:
        assert len(records)==len(y)
        by={key:exe.summarize(records,y,key)for key in ('raw','O','V','head','output')}
        changes=sum(r['head']!=r['output']for r in records)
        defer=sum(r['relation']is None for r in records)
        out[name]=dict(assessment=by,changed=changes,deferred=defer)
        for r in records:
            if r['relation']is None:assert r['head']==r['output']
            else:assert r['relation']==r['output']
    out['controls']={}
    for label,data in [('primary',rows[191:207]),('transfer',rows[207:232]),('other',rows[232:])]:
        out['controls'][label]=dict(total=len(data),deferred=sum(r['relation']is None for r in data),
                changed=sum(r['head']!=r['output']for r in data))
    return out
def run(tag,sig,trial):
    assert re.fullmatch('t[0-9]+',trial)and tag=='a2'
    base=basis()
    q,folder,rec,members,native,build=approval(tag,sig)
    plan=sha(pin(R/'qa/plan.md',qa.PL))
    work=exe.X/'authorcheck'/trial
    one,two,inp=inputs();n=len(inp)
    start=seal(work/'start.json',dict(utc=now(),plan=plan,technical=exe.XP,qualification=sig,script=sha(Path(__file__)),
           variants=[base['zip'],rec['zip']],prior_worker=exe.BINARY,worker=ordertest.BINARY,inputs=H(encode(inp)),labels=H(encode([one,two])),n=n))
    payload=read(folder/'expanded/spanver/learn66.json',rec['model'])
    references={};total={};digests={}
    for v in exe.EXE:
        prior,old=exe.call(BASE,BASESHA,v,inp,'old',work/v/'old')
        rows,meta=ordertest.call(folder,q['receipt'],v,inp,'author',work/v/'new')
        assert payload==ordertest.mk.reduce(read(ordertest.W/'weights/full0.json',rec['recipe']['weights'])['weights'])
        equal=parity(rows,inp,prior)
        outcome=scored(rows,one,two)
        keys=tuple('raw O V head relation output count share path'.split())
        predictions=H(encode([[r[x]for x in keys]for r in rows]))
        z=dict(utc=now(),equality=equal,old=old,new=meta,metrics=outcome,predictions=predictions,
              complete=H(encode(rows)),count=n,tokens=sum(r['count']for r in rows),five_means=sum(len(r['means'])for r in rows))
        references[v]=seal(work/v/'summary.json',z)
        print('Author suite',v,references[v],equal,flush=True)
        assert len(equal)==10 and all(y==n for y in equal.values())
        assert z['five_means']==5*n
        total[v]=outcome;digests[v]=[predictions,z['complete']]
    a,b=tuple(exe.EXE)
    assert total[a]==total[b]and digests[a][0]==digests[b][0]
    assert approval(tag,sig)[0]==q and base==basis()
    for s in ['design','transfer']:
        print(s,{k:r['strict']for k,r in total[a][s]['assessment'].items()})
    print('Aggregate',seal(work/'complete.json',dict(utc=now(),start=start,source=references,metrics=total[a],
          predictions_equal=True,runtime_digests=digests,feature_bytes_equal=digests[a]==digests[b],
          program=rec['method'],zip=rec['zip'],synthetic=True,M7=False,held=False)))
def static():
    one,two,x=inputs()
    tests=0
    for s in (one,two):
        v=exe.summarize([{'copy':r['spans']}for r in s],s,'copy')
        assert v['strict']==v['exact_with_type']==v['n']==len(s)
        tests+=len(s)
    print('Invented cases only',tests,len(x)-tests,H(encode(x)))
if __name__=='__main__':
    if sys.argv[1:]==['static']:static()
    else:run(*sys.argv[1:])
