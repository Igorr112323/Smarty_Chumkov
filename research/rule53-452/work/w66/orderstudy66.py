"""A-only fitting, C-only ranking and frozen, aggregate-only T for the interval experiment."""
from control66 import *
FIT='741e9773614751c9bcf4dafcaa4f3318a9a8a257d2c265703e94d4b65ea8dc53'
PIN='f73ebbcd9a1bcf24ae6a5e2495463a0c75ad6c2a0c68e56a3c8b28cc75e26852'
REGISTERED='bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c'
pin(R/'orderfit66b.py',FIT);pin(R/'relationaudit66.py',PIN)
import orderfit66b as alg
import relationaudit66 as rel
from fractions import Fraction
st=alg.st;m=alg.m;D=alg.D;SC=st.SC
np=alg.np
assert rel.st is st and st.m is m
def spec():
    rel.confirm(REGISTERED)
    marks={'plan.md':alg.PLAN,'segments66.py':alg.RUNTIME,
        'counters.md':'5d5f9849b1e36121601f1a3d30974dabd75f7b672b0075755ce57f52ad51ada0',
        'technical/s1.json':'06b6d6d15bbf148cb71b46626b1298d589be687c59af5b19b933210d8658bf53',
        'technical/s2.json':'bef969fe69f989fc7d539667a77ba11e16f840b2057d336c96ee65d0eb28c67c'}
    for x,h in marks.items():pin(D/x,h)
    return dict(binding=REGISTERED,parts=marks,fit=FIT,program=sha(Path(__file__)),ingress=PIN,initial=st.setup(),
         grid=H(encode(alg.MENU)),pools=H(encode(alg.POOLS)),n=len(alg.MENU),versions=[np.__version__,alg.sklearn.__version__,alg.scipy.__version__])
def register():
    assert not(st.L/'begin.json').exists()and not(st.rb.REF/'T/input.json').exists()
    menu=st.ensure(D/'menu.json',dict(positions=alg.MENU,sets=alg.POOLS))
    print('Registered',seal(D/'before.json',dict(program=spec(),menu=menu,utc=now())))
def check(locked):
    opened=read(D/'before.json',locked)
    assert encode(opened['program'])==encode(spec())
    assert encode(read(D/'menu.json',opened['menu']))==encode(dict(positions=alg.MENU,sets=alg.POOLS))
def make_features(g):
    rows=[alg.seg.encode(r['model_output'],r['document_text'])for r in g]
    assert len(rows)==551
    return rows
def fitted(g,f,groups,x,src,s,k,lock,begin):
    key=st.safe_idx(s,k)
    ids,split=st.prepare(g,f,groups,s,k)
    source=H(encode([src[i] for i in ids]))
    w,info=alg.learn(g,x,src,ids)
    assert info['selection']==split['A']and info['fitted']+info['excluded']==len(ids)
    item=dict(selection=lock,start=begin,source=source,partition=split,info=info,weights=w,parameters=H(encode(w)))
    sig=st.ensure(D/'weights'/(key+'.json'),item)
    print('Ordered fit',key,sig,now(),flush=True)
    return w,sig
def verified(d):
    weights={}
    for s in SC:
        for k in range(5):
            key=st.safe_idx(s,k)
            values=read(D/'weights'/(key+'.json'),d['weights'][key])
            assert values['parameters']==H(encode(values['weights']))
            assert values['selection']==d['registration']and values['start']==d['start']
            assert values['partition']['s']==s and values['partition']['k']==k and values['partition']['intersections']==0
            weights[key]=values['weights']
    return weights
def positions(d,s):
    p={'rule53':[0]*5,'rule53-vessel-2':[1]*5}
    p.update({'fixed-'+n:[index]*5 for n,index in d['fixed'].items()})
    p.update({'nested-'+n:indices for n,indices in d['nested'][s].items()})
    assert len(p)==17
    return p
def compute(g,f,features,source,primary,weights,x,s,role,root,control,reference,grid=None):
    assert role in ('C','T')and(grid is None)==(role=='T')
    known=st.rb.restore(role,'C'if role=='C'else root['decision'],control,g,f,s)
    prior=read(rel.ZONE/'counts'/role/(s+'.json'),reference['scheme'][s])['reports']
    _,statement,_=rel.evaluate_mode(g,f,s,role,[root['global_choice']]*5,source,primary,known)
    options=positions(x,s)
    variants={k:[]for k in options}
    exact=0
    for i,obj in enumerate(g):
        k=st.idx(f[s][i],role)
        fitted=weights[st.safe_idx(s,k)]
        anchors=alg.anchors(known,i)
        wanted=set(values[k]for values in options.values())
        pred=alg.records(obj,features[i],anchors,fitted,wanted)
        for j in set(options[v][k]for v in ('fixed-all','nested-all','fixed-direct','nested-direct')):
            check=alg.standalone(obj,anchors,fitted,alg.MENU[j])if j>1 else anchors['OV'[j]]
            assert check==pred[j]
            exact+=1
        for name,by_k in options.items():variants[name].append(m.stable(pred[by_k[k]],obj['model_output']))
    variants['fixed-statement']=statement
    variants['raw']=known[st.CODE[0]]
    reports={};matrix={}
    for name,items in variants.items():
        measured=m.block(g,items,f,s,role)
        if name in prior:assert measured==prior[name],name
        if name=='raw':assert measured==st.rb.check()[st.CODE[0]][s+'.'+role]
        if role=='C' and name in options:
            for k,j in enumerate(options[name]):
                assert measured['folds'][k]==grid[k,j].tolist()
        if role=='T':
            observations=m.independent.matrix(g,items)
            assert m.digest(observations)==measured['observations']
            matrix[name]=[list(map(int,r))for r in observations]
        reports[name]=measured
    assert len(reports)==19
    return dict(reports=reports,standalone=exact,parameters=options),matrix
def assembly(fixed,summary):
    def priority(name):
        detail=[summary[s]['reports'][name]for s in SC]
        rank=m.priority([y['total']for y in detail],0)
        return rank[:2],all(y['accept']['pass_D']and y['accept']['pass_M1_M6']for y in detail)
    new,full=priority('fixed-all')
    candidates=('rule53','rule53-vessel-2','fixed-statement')
    better={name:new>priority(name)[0]for name in candidates}
    build=fixed['all']>=2 and (all(better.values()) or full)
    return dict(choice=fixed['all'],improvement=better,complete_on_C=full,build=bool(build),basis='two pooled C only')
def train(lock,key,extra):
    check(lock)
    assert not(D/'decision.json').exists()and not(st.rb.REF/'T/input.json').exists()
    src=read(rel.ZONE/'counts/C/complete.json',extra)
    assert src['freeze']==key and src['control']==rel.BASEC
    root,base,_,primary,g,f,groups,data=rel.prepare(key,'C',rel.BASEC)
    start=st.ensure(D/'start.json',dict(program=spec(),registration=lock,core=key,marks=extra,plan=alg.PLAN,begin=base['begin']))
    features=make_features(g)
    weights={};keys={};matrices={};signatures={};notes={}
    for s in SC:
        for k in range(5):
            name=st.safe_idx(s,k)
            weights[name],keys[name]=fitted(g,f,groups,features,data,s,k,lock,start)
        known=st.rb.restore('C','C',rel.BASEC,g,f,s)
        mat,notes[s]=alg.count_grid(s,g,features,weights,f,known)
        matrices[s]=mat
        assert int(mat.min())>=0 and int(mat.max())<2**31
        raw=mat.astype('<i4').tobytes('C')
        p=D/('grid-'+s+'.i4')
        signatures[s]=sha(pin(p,H(raw)))if p.exists()else save(p,raw)
        print('Ordered grid',s,notes[s],now(),flush=True)
    fixed,nested,ranking=alg.ranks(matrices)
    rank=st.ensure(D/'ranks.json',ranking)
    dec=dict(registration=lock,core=key,start=start,control=extra,signature=signatures,weights=keys,grid=notes,
             rank=rank,program=spec(),nested=nested,fixed=fixed,params={k:alg.MENU[i]for k,i in fixed.items()},T_used=False)
    assert encode(verified(dec))==encode(weights)
    reports={}
    for s in SC:
        reports[s],_=compute(g,f,features,data,primary,weights,dec,s,'C',root,rel.BASEC,src,matrices[s])
    dec['C']=st.ensure(D/'C.json',reports)
    dec['assembly']=assembly(fixed,reports)
    dec['utc']=now()
    print('Ordered frozen',seal(D/'decision.json',dec),dec['assembly'],flush=True)
def authenticated(sig):
    x=read(D/'decision.json',sig)
    check(x['registration'])
    assert not x['T_used']and x['program']==spec()
    matrices={}
    for s in SC:
        raw=pin(D/('grid-'+s+'.i4'),x['signature'][s]).read_bytes()
        matrices[s]=np.frombuffer(raw,dtype='<i4').reshape(5,len(alg.MENU),25)
    fixed,nested,rank=alg.ranks(matrices)
    assert x['fixed']==fixed and x['nested']==nested and read(D/'ranks.json',x['rank'])==rank
    assert x['assembly']==assembly(fixed,read(D/'C.json',x['C']))
    return x
def frozen(sig,extra):
    dec=authenticated(sig)
    report=read(rel.ZONE/'counts/T/complete.json',extra)
    assert report['part']=='T'and report['freeze']==dec['core']and not(D/'complete.json').exists()
    control=report['control']
    root,base,_,primary,g,f,groups,data=rel.prepare(dec['core'],'T',control)
    assert read(st.L/'complete.json',report['primary'])['freeze']==root['decision']
    start=st.ensure(D/'start-T.json',dict(program=spec(),selection=sig,extra=extra,control=control))
    x=make_features(g);weights=verified(dec)
    paths={};intervals={}
    for s in SC:
        summary,matrix=compute(g,f,x,data,primary,weights,dec,s,'T',root,control,report)
        paths[s]=st.ensure(D/(s+'-T.json'),summary)
        print('Ordered verified',s,paths[s],now(),flush=True)
        for ref in ('rule53','rule53-vessel-2','fixed-statement'):
            label=s+'-'+ref
            stats=st.intervals(matrix,groups,ref)
            assert stats['totals']=={k:v['total']for k,v in summary['reports'].items()}
            intervals[label]=st.ensure(D/'uncertainty'/(label+'.json'),stats)
            print('CI',label,now(),flush=True)
    print('Ordered T',seal(D/'complete.json',dict(start=start,program=spec(),selection=sig,reference=extra,
            pairs=len(g),groups=len(groups),utc=now(),reports=paths,intervals=intervals,held=False,val=False,M7=False,M8=False)))
def full(sig,complete):
    dec=authenticated(sig)
    assert read(D/'complete.json',complete)['selection']==sig and dec['assembly']['build']
    doc=read(rel.ZONE/'freeze.json',dec['core'])
    _,g,f,groups,data,_=st.start(read(st.L/'decision.json',doc['decision'])['begin'])
    w,proof=fitted(g,f,groups,make_features(g),data,'full',0,dec['registration'],dec['start'])
    params=dec['params']['all']
    assert params[0]in range(4)
    result=dict(selection=sig,receipt=complete,weights=proof,options=params,program=spec())
    print('Ordered full',st.ensure(D/'full.json',result))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    {'register':register,'train':train,'frozen':frozen,'full':full}[cmd](*args)
