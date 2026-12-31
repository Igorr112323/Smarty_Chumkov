"""Rebuild the 11 nested fits of gfit and credit, with another read-only receiver for a rule53 adjustment."""
from start65 import *
import context65 as origin
from ridge import borders65 as geo,solve65 as ridge
import replay65 as rp
import train65 as base
import time,gc,traceback,math
from credit import contrast65 as sig,solve65 as fitter
from spanver.module import lexical_session
from common63 import contribution
import recount63 as independent
HERE=Path(__file__).resolve()
DIR=U/'ridge'
REG='d9d25a9e048a92111bc0e54d1f3c8ab66cbf8addbfc2b212728d886e43ddb842'
def inputcheck():
    assert __debug__ and sha(DIR/'registration.json')==REG
    reg=read(DIR/'registration.json')
    assert reg['plan']==sha(DIR/'plan.md')
    for n,h in reg['inputs'].items():assert sha(U/n)==h
    for n,h in reg['functions'].items():assert sha(S60/n)==h
    assert sha(V/'code/pathfit63.py')==reg['extract'] and sha(V/'oldref/train.in.z')==reg['cache']
    src=read(U/'pair/entry.json')
    assert sha(U/'pair/entry.json')=='6eeb93d0d6dba7869f548b818965165c49db61d85c007509a72a7163e0688bf8'
    for n,h in src['signed'].items():assert sha(U/n)==h
    assert sha(DIR/'entry.json') and read(DIR/'entry.json')['reg']==REG
    for n,h in read(DIR/'entry.json')['programs'].items():assert sha(U/n)==h
    return dict(reg=REG,entry=sha(DIR/'entry.json'),script=sha(HERE),original=origin.control(),gfit=reg['inputs']['gfit/a1/complete.json'])
def build_fast(ids,rows,cache,tools):
    hit=tools['hit']
    tw=[];tu=[]
    for i in ids:
        a=rows[i]['model_output']
        gold=tools['coords'](rows[i]['spans'])
        z,parts=cache[i]['fast']
        tw.append((z,[int(bool(gold)),int(any(hit((0,len(a)-1),s)for s in gold)),
               min(1,sum(b-l+1 for l,b in gold)/len(a))]))
        for l,h,x in parts:tu.append((x,[int(any(hit((l,h),s)for s in gold))]))
    return (*tools['fit36'](tw),*tools['fit36'](tu))
def receiver(mod,cache,tools,rows):
    prior=mod['Capture']
    rt=mod['rt']
    state={}
    class Observer(prior):
        def __init__(self,idx,part,g,weights,ids,keys):
            super().__init__(idx,part,g,weights,ids,keys)
            state.clear()
            state.update(rows=[],edges=[],sizes=[],fast=[],dropped=Counter(),seen=set())
            self.scales={}
            assert rows is g
            for k in sorted({part[i]for i in idx}):
                inside=[i for i in idx if part[i]!=k]
                outside=[i for i in idx if part[i]==k]
                mod['disjoint'](inside,outside,ids,keys)
                assert not set(inside)&set(outside) and sorted(inside+outside)==sorted(idx)
                s=build_fast(inside,rows,cache,tools)
                state['fast'].append(dict(k=k,train=digest(inside),excluded=digest(outside),
                                          count=[len(inside),len(outside)],heads=digest(s),overlap=0))
                self.scales[k]=s
        def __call__(self,i,sample,pair,rec,model,op):
            super().__call__(i,sample,pair,rec,model,op)
            assert i not in state['seen'] and i in self.idx
            state['seen'].add(i)
            row=rows[i];a=row['model_output'];d=row['document_text']
            g,_,off,on,allowed,_=rt.z.observed(sample,pair[0]['coords'],op,model)
            span=rt.z.localize(sample,rec,model,on)
            if op[0] in ('clear','add') or not allowed or len(span)!=1:
                state['dropped']['nonlocal']+=1
                return
            if sig.old.dual.skip(a,d):
                state['dropped']['long']+=1
                return
            assert rt.xm.sem_apply(span,op)==span
            scores=sig.ev.fast_scores(cache[i]['fast'],self.scales[self.parts[i]])
            with lexical_session():
                view=sig.old.dual.gate.sup.Support(a,d)
                x=sig.vector(a,d,rt.xm.clean_document(d),span[0],g,scores,view)
            audit=independent.evidence(row)
            def count(guess):
                r=tuple(contribution(row,guess))
                assert r==audit(guess)
                return r
            xx=count(span);full=count(((0,len(a)-1),))
            length=sum(xx[12:16])
            assert xx[8]+xx[9]==full[8]+full[9]==1 and full[12]==xx[12]+xx[14]
            y=(int(bool(row['spans'])),int(xx[8]),int(full[8]),xx[12]/max(1,xx[12]+xx[13]),full[12]/length)
            state['rows'].append((x,y,self.weights[i]))
            state['sizes'].append((i,len(x),length))
            with lexical_session():
                candidates,vec=geo.describe(a,span[0],g,scores,view,rec,model,rt.z.xx)
            targets=[]
            assert candidates and candidates[0]==span[0] and (0,len(a)-1) in candidates
            assert len(candidates)==len(vec)<=32
            for coords in candidates:
                z=count((coords,))
                assert z[8]+z[9]==1 and sum(z[12:16])==length and length>=1
                targets.append((z[8],(2*z[12]-.58*(z[12]+z[13]))/length,z[0]))
            state['edges'].append((vec,tuple(targets),float(self.weights[i])))
    mod['Capture']=Observer
    assert mod['onefit'].__globals__['Capture'] is Observer
    return state
def prepare(mod,path):
    f,training=origin.preparation(mod)
    g=training[0]
    cache=unpack(V/'oldref/train.in.z')
    assert len(cache)==len(g)==551
    reproduced=0
    for i,(entry,row)in enumerate(zip(cache,g,strict=True)):
        with lexical_session():
            fast=sig.old.dual.evidence(row['model_output'],row['document_text'])
        assert digest(entry['fast'])==digest(fast)
        reproduced+=1
    proof=once(path/'verified.json',dict(utc=now(),n=reproduced,fast=digest([x['fast']for x in cache]),source=sha(V/'oldref/train.in.z')))
    tools=base.base_functions()
    print('Verified fast',reproduced,proof,now(),flush=True)
    state=receiver(mod,cache,tools,g)
    return f,training,cache,tools,proof,state
def study(tag):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    sys.addaudithook(origin.guard)
    control=inputcheck()
    dest=DIR/tag
    start=once(dest/'start.json',dict(utc=now(),inputs=control,labels=base.ALL,train_only=True,external=False))
    print('Start',start,now(),flush=True)
    mod=origin.toolkit()
    splits,training,cache,tools,verified,state=prepare(mod,dest)
    reports={}
    for label in base.ALL:
        scheme,k=base.parts(label)
        if label!='full':
            assigned=splits[scheme]
            a,c,t=role(assigned,k)
            for other in (c,t):mod['disjoint'](a,other,training[2],training[3])
        else:a,c,t,assigned=list(range(551)),[],[],splits['v7']
        _,ref,anchor=rp.fitting(label,(a,c,t))
        assert anchor==read(rp.LANE/'complete.json')['fits'][label]
        assert ref['label']==label and digest(a)==ref['fit_rows']
        fast=build_fast(a,training[0],cache,tools)
        assert digest(fast)==ref['part']['fast']
        past=read(origin.GP/'training.json')['folds'][label] if label!='full' else read(origin.GP/'full.json')['complete_train']
        pp=U/'gfit/a1'/label
        assert sha(pp/'complete.json')==read(pp.parent/'complete.json')['proof'][label]
        old=read(pp/'complete.json')
        assert past['twice'] and ref['fit_rows']==past['fit_rows']==old['fit_rows']
        path=dest/label
        begin=once(path/'start.json',dict(utc=now(),launch=start,features=verified,fit=digest(a),n=len(a),
                  fast=digest(fast),parent=anchor,active=old['active']))
        clock=time.perf_counter()
        original,notes=mod['onefit'](label,a,assigned,*training)
        assert jbytes(notes)==jbytes(past['details']) and jbytes(original)==jbytes(read(pp/'weights.json'))
        assert old['model']==sha(pp/'weights.json')==past['sha256']
        assert sha(pp/'active.json')==old['active']
        assert sorted(state['seen'])==sorted(a)
        assert len(state['rows'])+sum(state['dropped'].values())==len(a)
        assert len(state['fast'])==(5 if label=='full' else 3)
        model,logs=fitter.solve(state['rows'])
        assert (model,logs)==fitter.solve(state['rows'])
        assert len(model['heads'])==4 and len({digest(h)for h in model['heads']})==4
        cp=U/'credit/a1'/label
        assert sha(cp/'complete.json')==read(cp.parent/'complete.json')['proof'][label]
        prior=read(cp/'complete.json')
        assert prior['fit']==digest(a) and prior['gp']==old['active'] and prior['fast']==state['fast']
        assert sha(cp/'weights.json')==prior['weights']
        assert read(cp/'weights.json')==json.loads(jbytes(model))
        assert prior['loss']==json.loads(jbytes(logs)) and prior['features']==digest(state['rows'])
        assert prior['record']==digest(state['sizes']) and len(state['rows'])==len(state['edges'])
        model,logs=ridge.solve(state['edges'])
        assert (model,logs)==ridge.solve(state['edges'])
        assert len(model['coefs'])==2 and all(x>0 for x in logs['varying'])
        saved=once(path/'weights.json',model)
        assert jbytes(model)==jbytes(read(path/'weights.json'))
        packed=len(zlib.compress(jbytes(model),9))
        note=dict(utc=now(),start=begin,fit=digest(a),training=len(a),weights=saved,repr_bytes=packed,
                  verified=verified,credit=prior['weights'],rank_features=digest(state['edges']),fast=state['fast'],record=digest(state['sizes']),features=digest(state['rows']),
                  excluded=state['dropped'],gp=old['active'],prior_equal=True,fit_twice=True,loss=logs,
                  nested=digest(notes),seconds=time.perf_counter()-clock)
        reports[label]=once(path/'complete.json',note)
        print('Fit',label,len(a),logs['n'],saved[:15],max(x['error']for x in logs['fits']),packed,now(),flush=True)
        del original,notes,model
        gc.collect()
    assert inputcheck()==control
    print('Complete',once(dest/'complete.json',dict(utc=now(),inputs=control,start=start,proof=reports,trained=11,metrics=False)),flush=True)
if __name__=='__main__':
    try:study(*sys.argv[1:])
    except Exception as exc:
        path=DIR/sys.argv[1]
        detail=[(Path(f.filename).name,f.name,f.lineno)for f in traceback.extract_tb(exc.__traceback__)]
        if path.is_dir()and not (path/'complete.json').exists()and not (path/'failure.json').exists():
            once(path/'failure.json',dict(utc=now(),error=type(exc).__name__,frames=detail,script=sha(HERE)))
        raise
