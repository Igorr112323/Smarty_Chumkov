"""End-to-end synthetic regression. Arguments and results are deliberately distinct from protocol testing."""
from verifyrelease65b import *
import verifyrelease65b as current
import verifyupdate65 as prior
import runpy
from collections import Counter
ROOT_SYN=U/'authored'
ANCHOR_SYN='822b67e221e963524b737c44fed6f450d01fa1b25da605e2108edef8305c8dff'
SELF=Path(__file__).resolve()
def fixed():
    assert sha(ROOT_SYN/'registration.json')==ANCHOR_SYN
    r=read(ROOT_SYN/'registration.json')
    assert r['base']==PLAN and r['plan']==sha(ROOT_SYN/'plan.md')
    for n,h in r['inputs'].items():assert sha(U/n)==h
    assert sha(Path(current.__file__))=='857865957fde7e11dcff7fa1adf0d4737b7229e0b72cd1911869a59cb0d7a733'
    assert sha(Path(prior.__file__))==r['inputs']['verifyupdate65.py']
    assert sha(U/'signstage/entry.json')=='61dc2be0478b973a811829142ea69d9325363ea3a1430bb11b34fb53d6e152fd'
    spec=ROOT_SYN/'empty/registration.json'
    assert sha(spec)=='0be60b1efeeec3b3d743e8d1c3222d44c31f27109225fa8541a53800605e252e'
    assert sha(spec.parent/'plan.md')==read(spec)['plan']
    for n,h in read(spec)['inputs'].items():assert sha(U/n)==h
    return dict(empty=sha(spec),reg=ANCHOR_SYN,code=sha(SELF),current=sha(Path(current.__file__)),prior=sha(Path(prior.__file__)))
def extra():
    doc='Кран перевозит 35 тонн. Платформу отправят в пятницу.'
    for answer in (doc,doc.replace('35','37'),doc.replace('пятницу','субботу')):
        for sep in (' ', ' ', '\n','\r\n\r\n'):
            for caps in (False,True):
                for mark in ('.','!'):
                    def render(line,reverse):
                        pieces=line.rstrip('.').split('. ')
                        if reverse:pieces=pieces[::-1]
                        s=(mark+sep).join(pieces)+mark
                        if sep==' ':s=s.replace(' ',sep)
                        return s.upper() if caps else s
                    for order in (False,True):
                        yield render(answer,False),render(doc,order)
        for la in (2500,2501):
            for ld in (24000,24001):
                yield answer.ljust(la),doc.ljust(ld)
def data():
    unit=runpy.run_path(str(U/'clauses/testb.py'))
    old=list(unit['fixtures']())+list(unit['more']())
    authored=[(a,d,e)for name,a,d,_,e in old]
    independent_set=[(r['answer'],r['document'],r['expected'])for r in read(U/'factcheck/oracle.json')]
    assert len(authored)==552 and len(independent_set)==99
    items=[];sets={};bad=[];original=[]
    for key,values,count in [('unit',authored,523),('examples',independent_set,84)]:
        examples=[];defer=[]
        for a,d,exp in values:
            original.append((a,d))
            if not a.strip() or not d.strip():
                assert exp is None and key=='unit'
                bad.append((a,d))
                continue
            idx=len(items)
            items.append((a,d))
            if exp is None:defer.append(idx);continue
            gold=[dict(start=l,end=h,type=k)for l,h,k in exp]
            stable(gold,a)
            examples.append(dict(pair_id='own'+str(idx),document_text=d,model_output=a,spans=gold))
        assert len(examples)==count
        sets[key]=(examples,defer)
    addition=list(extra())
    assert len(addition)==108
    items.extend(addition)
    items=items+items[:3]+items[-3:]
    assert len(items)==763 and len(bad)==2 and all(a.strip() and d.strip()for a,d in items)
    allrows=original+addition+items[-6:]
    assert len(allrows)==765 and allrows[:3]==items[:3]
    return items,sets,bad,digest(allrows)
def invalid(ver,box,current,bad):
    child=ROOT_SYN/'empty/disabled.py'
    assert sha(child)=='0a95c3d6ccd1d3378bc26ee818a1d3edc10e2583a5a3aab35621b9eb6f908739'
    exe=Path(os.environ['PY10'])if ver==VERSIONS[0]else Path(sys.executable)
    outputs=[]
    for folder in (box/'base',box/'expanded',current/'expanded'):
        src=folder/'spanver/product.py'
        assert src.resolve()==src and U in src.parents
        proc=subprocess.run([str(exe),'-B','-I','-S','-X','utf8',str(child),sha(src)],cwd=folder,
                             input=jbytes(bad),capture_output=True,check=True,timeout=60)
        assert not proc.stderr
        v=json.loads(proc.stdout)
        assert v['version']==ver and v['executable']==sha(exe)
        outputs.append(v['expected'])
    assert len(outputs[0])==2 and outputs[0]==outputs[1]==outputs[2]
    return dict(tests_per_path=2,paths=3,signature=digest(outputs))
def summary(sets,preds):
    result={}
    for key,(rows,ambiguous) in sets.items():
        outcomes=[preds[int(row['pair_id'][3:])]for row in rows]
        counts=score(rows,outcomes)
        exact=positives=correct=truth=0
        for row,vals in zip(rows,outcomes,strict=True):
            value=lambda items:tuple((w['start'],w['end'],w['type'])for w in items)
            state=value(vals)==value(row['spans'])
            exact+=int(state)
            if row['spans']:truth+=1;positives+=int(state)
            else:correct+=int(state)
        result[key]=dict(counts=counts,exact=exact,positive_exact=positives,clean_exact=correct,errors=truth,
                        clean=len(rows)-truth,ambiguous=len(ambiguous),flagged_ambiguous=sum(bool(preds[i])for i in ambiguous))
        assert counts['total'][16]+counts['total'][18]==truth and exact==positives+correct
    return result
def opened(module,folder,expected,weights,info):
    assert re.fullmatch('i[a-z0-9]+',folder)
    d=module.EXT/folder
    assert sha(d/'complete.json')==expected
    box=d/'copy-1';r=read(d/'complete.json')['receipt']
    assert r==read(box/'receipt.json') and sha(box/'spanver-0.2.3+rule53.zip')==r['zip']
    family=r['recipe']['family']
    assert family=='vessel'
    s,record=module.pinned(family)
    assert s['fixed']==2 and s['params']==r['recipe']['settings']
    layout=module.inputs(box,r['recipe'],weights,info)
    return box,r,layout
def address(tag,a,b):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    assert re.fullmatch('i[a-z0-9]+',a) and re.fullmatch('i[a-z0-9]+',b)
    return ROOT_SYN/tag
def run(tag,a,aa,b,bb):
    pin=fixed()
    folder=address(tag,a,b)
    record=read(ROOT_SYN/'entry.json')
    assert record['script']==pin['code'] and record['reg']==ANCHOR_SYN
    assert record['plan']==sha(ROOT_SYN/'plan.md')
    assert sha(U/'vessel/a1/complete.json')==record['closed']
    assert (a,aa,b,bb)==tuple(record['boxes'])
    model,info=get_weights('full',{})
    early=opened(prior,a,aa,model,info)
    new=opened(current,b,bb,model,info)
    assert early[2]==new[2]
    r=new[1]['recipe']
    for k in ('raw_context','model','settings','history','D1','gate','fast','raw_gfit','core_choice','scales','method'):
        assert early[1]['recipe'][k]==r[k]
    fast=params_for('vessel','full',info,model['base'])
    items,sets,bad,allinputs=data()
    begin=once(folder/'start.json',dict(utc=now(),identity=pin,launch=sha(ROOT_SYN/'entry.json'),count=len(items),
           all_inputs=allinputs,invalid=digest(bad),fixtures=digest(items),bytes=len(jbytes(items)),labels=digest(sets),rehearsal=True))
    versions={};together={};metrics={};rejected={}
    for ver in VERSIONS:
        print('Synthetic',ver,len(items),now(),flush=True)
        rejected[ver]=invalid(ver,early[0],new[0],bad)
        source=pathrun.run(new[0]/'base',new[2],ver,items)
        raw=source.pop('outputs')
        names=('raw','rule53','core')
        observer={n:[]for n in names}
        settings=read(U/'vessel/a1/menu.json')['parameters'][1]
        assert settings[0]==0 and settings[1:]==r['settings'][1:]
        for (ans,doc),row in zip(items,raw,strict=True):
            v=row['spans']
            with lexical_session():
                before=rule53.transform(v,ans,doc)
            with lexical_session():
                core=independent_pred(v,ans,doc,'vessel',settings,fast)
            for k,spans in zip(names,(v,before,core),strict=True):
                observer[k].append(stable(spans,ans))
        reports={};old=None
        for stage,(box,receipt,_) in [('L3',early),('L4',new)]:
            replies=candidate(box,ver,items,receipt)
            actual=replies.pop('outputs')
            cross=direct_compare(items,raw,actual,receipt['recipe'],fast)
            if old is not None:assert jbytes(actual)==jbytes(old)
            old=actual
            reports[stage]=dict(path=receipt['zip'],runtime=replies,compare=cross,digest=digest(actual))
        together[ver]=old
        observer['integrated']=[t['spans']for t in old]
        metrics[ver]={k:summary(sets,p)for k,p in observer.items()}
        versions[ver]=once(folder/(ver+'.json'),dict(utc=now(),start=begin,source=source,raw=digest(raw),
                                published=reports,metrics=metrics[ver]))
        print('Computed',ver,versions[ver],now(),flush=True)
    assert metrics[VERSIONS[0]]==metrics[VERSIONS[1]]
    assert rejected[VERSIONS[0]]==rejected[VERSIONS[1]]
    comparison=compare_env(together)
    assert pin==fixed() and (early,new)==(opened(prior,a,aa,model,info),opened(current,b,bb,model,info))
    proof=once(folder/'complete.json',dict(utc=now(),start=begin,versions=versions,comparison=comparison,
               count=len(items),invalid=rejected,metrics=metrics[VERSIONS[0]],authored_only=True,official_acceptance=False))
    print('Complete',tag,proof,comparison,now(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
