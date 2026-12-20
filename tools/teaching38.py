"""Domain-regularized, text-only ensemble. Never read any evaluation collection."""
from __future__ import annotations
import argparse,time,json,zlib
from pathlib import Path
import numpy as np
from tools.scoreboard38 import data,ROOT,REPORT,export,sha
from tools.worlds38 import raw
from tools.fit38 import indices,targets,build
from tools.corpus38 import get
from tools.portable38 import compact,write_model,FEATURES
from spanver.fact38 import checksum
from spanver.explain38 import new_columns
from spanver.readout38 import apply

SOURCES=['parallel','paraphrase','diverse','rewrite','manual','russian','notes']

def meaningful(name,style):
    if style=='all':return True
    if style in ('mask_only','mask_joint','mask_signal','mask_aware'):
        if 'mask_'in name:return True
        if style=='mask_only':return False
        if style=='mask_signal':
            return name.startswith(('F_semantic','F_guard','F_agree','F_asserted','F_dis','F_slot','F_detail','F_content','F_grounding','F_lift_','F_subjective','F_contrary','F_above_','F_hi_','F_lo_','F_spread_','F_mean_'))
        if style=='mask_aware':return name.startswith('F_')
        style='portable'
    # Exclude position and document/answer length proxies. Retain
    # disagreement with the document and internal contrasts.
    if name in ('first','last','index','units','density','ratio','length','doc_chars','doc_units','char','terms','words'):return False
    if style=='semantic'and not name.startswith('F_'):return False
    if style=='base'and name.startswith('F_'):return False
    if style=='lex' and ('top_'in name or 'context_'in name)and not name.endswith('top_count'):return False
    if style=='lex' and name.startswith('F_')and not name.startswith(('F_disc_','F_slot_','F_lift_','F_has_')):return False
    if style=='blind':
        return name.startswith(('F_','l_','g_','top_','diff_','rng_','context_','mean_','dev_','gap_'))
    return not any(term in name for term in [
        'paragraph_position','first_','last_','quote','ratio','breaks','punct','commas','title','ordinal',
        'latin','proper','listed','whole_list','citation','length','qmark','density','doc_','has_list'])

def block(group,rows,style):
    if style=='lex':
        from tools.encode38 import load
        from tools.facts38 import load as facts
        mat=load(group,['top-224n']if group=='gold'else (['top-224n']if group=='authored'else []),rows)
        cols,v,u,i=facts(group,rows)
        assert np.array_equal(i,mat['I'])
        z=[dict(zip(cols,val.T))for val in (v,u)]
    else:
        mat,z=raw(group,rows)
        if style.startswith('mask_'):
            from tools.masked38 import take
            mat=take(group,rows,mat)
    m=new_columns(mat,z)
    label,units=targets(rows,m)
    base={'I':m['I'],'rows':rows}
    for field,source,names,y in [('head','X','names',label),('unit','U','unit_names',units)]:
        columns=list(map(str,m[names]))
        chosen=sorted([key for key in columns if meaningful(key,style)])
        idx=[columns.index(k)for k in chosen]
        owner=m['I']if field=='unit'else np.arange(len(label))
        base[field]=dict(x=m[source][:,idx],names=chosen,y=y,owner=owner)
    return base

def training(m,ids,field,mass,form,hard,balanced):
    data=m[field]
    owner=data['owner']
    head=m['head']['y']
    valid=np.isin(owner,ids)
    kind=field=='unit'
    sizes=np.bincount(owner)
    # Whole-answer annotations often tell us nothing about which of
    # several distinct claims is unsupported. Marginalize those units out.
    broad=(head[owner,1]>.5)&(head[owner,2]>.86)&(sizes[owner]>1)
    w=np.ones(len(owner))
    if kind:
        w/=np.power(sizes[owner],.53)
        if form=='isolated':valid&=~broad
        if form=='mixture':w[broad]*=.23
        if form=='origin':
            # Treat an isolated salient segment as a separate target.
            w[head[owner,4]>.5]*=2.1
            w[broad]*=.18
    if hard:
        # Hard negatives are defined by a frozen pre-trained channel.
        # They are upweighted only inside the training partition.
        names=data['names']
        feature='F_hybrid' if 'F_hybrid'in names else 'F_disc_ungrounded'
        raw=data['x'][:,names.index(feature)]
        difficult=(raw>=.57)&(head[owner,0]==0)
        subtle=(raw<=.43)&(data['y'][:,0]>.5)
        w[difficult]*=1.65
        w[subtle]*=1.25
    if balanced:
        domains=np.array([r['domain']for r in m['rows']])
        group_sizes={d:sum(domains[ids]==d)for d in sorted(set(domains[ids]))}
        w*=np.array([max(15,group_sizes.get(k,0))**(-.46) for k in domains])[owner]
    weights=w[valid]
    if not len(weights):raise ValueError('empty learning group')
    return data['x'][valid],data['y'][valid],weights*(mass/weights.sum())

def regress(x,y,w,families,seed):
    parts=[]
    raw=[]
    for j,family in enumerate(families):
        if family in ('linear','ridge'):
            scorer,m=build(family,x,y,w,seed+j)
        else:
            from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
            klass=RandomForestRegressor if family=='rf'else ExtraTreesRegressor
            m=klass(n_estimators=56 if family=='rf'else 72,n_jobs=1,random_state=seed+j,
                    max_features=.17,min_samples_leaf=7 if family!='smooth'else 18,max_depth=8 if family!='smooth'else 6)
            m.fit(x,y,sample_weight=w)
            scorer=m.predict
        parts.append(scorer)
        raw.append([1./len(families),compact('extra'if family=='smooth' else family,m)])
    def predict(x):
        # Ridge projections are clipped before blending in the runtime.
        return sum(np.clip(p(x),0.,1.)/len(parts) for p in parts)
    return predict,raw

def train(tag,sources=(),mass=0.,style='portable',form='isolated',hard=False,balanced=False,families=('extra','linear'),seed=820):
    assert 0<=mass<=1 and (sources and mass>0 or not sources and mass==0)
    assert len(set(sources))==len(sources)and len(families)>0
    assert set(sources)<=set(SOURCES)
    start=time.monotonic()
    r,v,f,h=data()
    base=block('gold',r+v,style)
    extra=[block(group,get(group),style)for group in sources]
    for k in ('head','unit'):assert all(t[k]['names']==base[k]['names']for t in extra)
    print(tag,[(a,base[a]['x'].shape) for a in ('head','unit')],flush=True)
    shared={}
    for k in ('head','unit'):
        shared[k]=[training(t,np.arange(len(t['rows'])),k,mass/len(extra),form,hard,balanced)for t in extra]
    schedules=indices(r,v,f)if mass<1 else [('final',np.array([],dtype=int),np.arange(len(r+v)))]
    out={}
    runs=[]
    for j,(name,train_ids,test_ids) in enumerate(schedules):
        assert not set(train_ids)&set(test_ids)
        model={}
        branch='domain'if name in ('ruscibench','sberquad','mfava')else 'standard'
        note=dict(name=name,n_fit=len(train_ids),n_predict=len(test_ids))
        for q,k in enumerate(('head','unit')):
            pieces=shared[k][:]
            if mass<1:pieces.insert(0,training(base,train_ids,k,1.-mass,form,hard,balanced))
            x,y,w=[np.concatenate(seq)for seq in zip(*pieces)]
            assert np.isfinite(x).all() and np.isfinite(y).all() and abs(1.-w.sum())<1e-7
            w/=w.mean()
            scorer,params=regress(x,y,w,families,seed+101*j+q*11)
            target=branch+'_'+k
            if target not in out:out[target]=np.full(base[k]['y'].shape,np.nan)
            hit=np.isin(base[k]['owner'],test_ids)
            assert np.isnan(out[target][hit]).all()
            out[target][hit]=scorer(base[k]['x'][hit])
            model[k]=dict(columns=base[k]['names'],blend=params)
            note[k]=dict(samples=len(y),target_rates=list(map(float,np.average(y,weights=w,axis=0))))
        runs.append(note)
        if name=='final':sha_model=write_model(tag,model)
        print(tag,name,len(y),round(time.monotonic()-start,1),flush=True)
    for k in ('head','unit'):
        assert np.isfinite(out['standard_'+k]).all()
        lookup=base[k]['owner']<len(r)
        if mass==1:out['domain_'+k]=out['standard_'+k].copy()
        assert np.isfinite(out['domain_'+k][lookup]).all()
    model=json.loads(zlib.decompress((FEATURES/(tag+'.z')).read_bytes()))
    assembled=dict(X=base['head']['x'],U=base['unit']['x'],names=base['head']['names'],unit_names=base['unit']['names'])
    errors=[]
    for k,check in zip(('head','unit'),apply(assembled,model)):
        m=base[k]['owner']>=len(r)
        error=np.abs(check[m]-out['standard_'+k][m]).max()
        assert error<=1.e-10,error
        errors.append(float(error))
    target=FEATURES/(tag+'.npz')
    np.savez_compressed(target,**out)
    meta=dict(id=tag,runs=runs,training=sources,mass=mass,style=style,form=form,hard=hard,balanced=balanced,
        families=families,seed=seed,model=sha_model,archive=checksum(target),trainer=checksum(__file__),
        validation_error=errors,features=checksum('spanver/meaning38.py'),export=checksum('spanver/explain38.py'))
    export(REPORT/('export-'+tag+'.json'),meta)
    print('done',tag,sha_model,errors,round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sources',nargs='*',choices=SOURCES,default=[])
    p.add_argument('--mass',type=float,default=0.)
    p.add_argument('--style',choices=['all','semantic','blind','base','portable','lex','mask_only','mask_joint','mask_signal','mask_aware'],default='portable')
    p.add_argument('--form',choices=['isolated','mixture','origin','normal'],default='isolated')
    p.add_argument('--hard',action='store_true')
    p.add_argument('--balanced',action='store_true')
    p.add_argument('--families',nargs='+',choices=['extra','rf','linear','ridge','smooth'],default=['extra','linear'])
    p.add_argument('--seed',type=int,default=820)
    train(**vars(p.parse_args()))
