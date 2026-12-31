"""Full frozen product on two invented batteries. Never use for a claim about M7."""
from control66 import *
pin(R/'execution66.py','0fe3adf6b998620417da5851c17d2a6f1d0ba89df80228576c15c407239788b3')
import execution66 as exe
pin(R/'qa/approval66.py','5faed4c9ab35caaea7abc20363b35fc07a7dcef7d0529677b33fb6081138cece')
from qa import approval66 as qa
assert Path(qa.__file__)==R/'qa/approval66.py'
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
    assert re.fullmatch('t[0-9]+',trial)and tag=='a1'
    base=basis()
    q,folder,rec,members,native,build=qa.approved(tag,sig)
    plan=sha(pin(R/'qa/plan.md',qa.PL))
    work=exe.X/'authorcheck'/trial
    one,two,inp=inputs();n=len(inp)
    start=seal(work/'start.json',dict(utc=now(),plan=plan,technical=exe.XP,qualification=sig,script=sha(Path(__file__)),
           variants=[base['zip'],rec['zip']],worker=exe.BINARY,inputs=H(encode(inp)),labels=H(encode([one,two])),n=n))
    payload=read(folder/'expanded/spanver/learn66.json',rec['model'])
    references={};total={};digests={}
    for v in exe.EXE:
        prior,old=exe.call(BASE,BASESHA,v,inp,'old',work/v/'old')
        rows,meta=exe.call(folder,q['receipt'],v,inp,'author',work/v/'new')
        equal=exe.checks(rows,inp,payload,prior)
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
    assert qa.approved(tag,sig)[0]==q and base==basis()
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
