"""Numerical comparisons and active model exports for XGL. No training or model selection."""
from guard import *
import grid_xgl as grid
import zlib
rt=grid.r
def compare_controls(report):
    coords=read(D/'local/coords.json')
    assert report['local_coords']==sha(D/'local/coords.json')
    checks={};n=0
    for q,(family,i) in enumerate(grid.CONTROL):
        old_path=W/family/'results.json'
        previous=read(old_path)
        assert filehash(old_path)==read(W/family/'complete.json')['results']
        item=dict(source=sha(old_path),family=family,index=i,xgl=q,coords={})
        for panel,groups in report['metrics'].items():
            t=groups[str(q)]
            assert previous['metrics'][panel][str(i)]==t
            assert digest(coords[panel][str(q)])==t['coords'] and len(coords[panel][str(q)])==551
            item['coords'][panel]=t['coords'];n+=551
        checks[family+str(i)]=item
    assert len(checks)==6 and n==13224
    return write_json(D/'controls.json',dict(lock=sha(D/'lock.json'),results=sha(D/'results.json'),
        checks=checks,total=n,exact=True,old_C=read(D/'benefit.json')['controls']))
def changes(g,splits,report):
    """Per-fold transitions. Endpoints are never written to this report."""
    numbers=report['metrics']
    coords=read(D/'local/coords.json')
    paired=read(D/'paired-nested.json')
    others=read(D/'local/paired-nested.json')
    assert paired['coords']==sha(D/'local/paired-nested.json')
    results={}
    def diff(i,first,second):
        y=bool(g[i]['spans']);a,b=bool(first),bool(second)
        return int(not a and b and y),int(not a and b and not y),int(a and not b and not y),int(a and not b and y),int(a==b and first!=second),int(a==b)
    label='fixed_fn new_fp fixed_fp new_fn only_region same'.split()
    for panel,candidates in coords.items():
        scheme,part=panel.split('.')
        fold=[(t-int(part=='C'))%5 for t in splits[scheme]]
        results[panel]={}
        for key,trial in candidates.items():
            bases={'XGJ799':('5',candidates['5'],numbers[panel]['5'])}
            if key.startswith('nested'):
                bases['K0']=('without_'+key,others[panel][key],paired['metrics'][panel][key])
            else:
                for k in range(3):
                    if grid.MENU[int(key)][0]<=k:continue
                    neighbor=str(grid.ctrl(int(key),k))
                    if neighbor in candidates:
                        bases['K'+str(k)]=(neighbor,candidates[neighbor],numbers[panel][neighbor])
            summary={}
            for name,(anchor,initial,base) in bases.items():
                rows=[]
                for t in range(5):
                    effects=[diff(i,a,b) for i,(a,b) in enumerate(zip(initial,trial,strict=True)) if fold[i]==t]
                    counts=list(map(sum,zip(*effects,strict=True)))
                    u,v,w,x,z,s=counts
                    assert u+v+w+x+s==len(effects) and z<=s
                    p,f,n,m=base['folds'][t][16:20]
                    assert numbers[panel][key]['folds'][t][16:20]==[p+u-x,f+v-w,n-u+x,m-v+w]
                    rows.append(dict(zip(label,counts,strict=True)))
                summary[name]=dict(anchor=anchor,folds=rows,micro={k:sum(x[k] for x in rows) for k in label})
            results[panel][key]=summary
    return write_json(D/'changes.json',dict(lock=sha(D/'lock.json'),results=sha(D/'results.json'),
            paired=sha(D/'paired-nested.json'),transition_fields=label,summaries=results))
def restore(model,active,recipe):
    """Rejoin the projection with the omitted fields, preserving every value exactly."""
    k,h,b,p,d,c=recipe
    omitted={'schema':digest(model['schema']),'law':digest(model['law']),
       'forest.E':digest(model['forest']['E']),'forest.T':digest(model['forest']['T']),
       'locator.0':digest(model['locator'][0]),'locator.1.1.0':digest(model['locator'][1][1][0])}
    restore=dict(model)
    for name in ('heads','theta','hist','conditional','whole'):restore[name]=active[name]
    restore['forest']=dict(model['forest'],W=active['forest']['W'])
    rank,loc=active['locator'][1]
    restore['locator']=[model['locator'][0],[rank,[model['locator'][1][1][0],loc[1]]]]
    restore['xz']=[active['xz'][s] if 'xz' in active and s==1 else q for s,q in enumerate(model['xz'])]
    for i,layer in enumerate(model['xz']):
        if 'xz' not in active or i!=1:omitted['xz.'+str(i)]=digest(layer)
    banks=[(model['tables'][1],model['letters']),*model['novel']]
    saved=[]
    chosen=rt.branch(k,h) if k>=0 else -1
    for i,(z,heads) in enumerate(banks):
        root='bank.'+str(i)
        if i!=chosen:
            omitted[root]=digest((z,heads))
            saved.append((z,heads))
            continue
        omitted[root+'.head0']=digest(heads[0]);omitted[root+'.head1']=digest(heads[1])
        mu,scale,rows=active['letters']
        keep=((0,1),(0,2),(0,))[b]
        assert len(rows)==len(keep)
        weights=list(heads[2][2])
        for index in range(3):
            if index in keep:weights[index]=rows[keep.index(index)]
            else:omitted[root+'.row'+str(index)]=digest(weights[index])
        saved.append((active['tables'][1],[heads[0],heads[1],[mu,scale,weights]]))
    if k>=0:f=active['tables'][0]
    else:
        f=model['tables'][0]
        omitted['first']=digest(f)
    restore['tables']=(f,saved[0][0]);restore['letters']=saved[0][1];restore['novel']=saved[1:]
    assert jbytes(restore)==jbytes(model)
    return omitted
def projection(tag,model,index,path):
    t=grid.MENU[index]
    active=rt.active_model(model,t)
    assert not set(active)&{'novel','teacher','vocabulary','law','encoder','descriptor','lexicon'}
    if t[0]>=0:
        assert len(active['tables'])==2 and all(len(x)==4096 for x in active['tables'])
        mu,scale,coeff=active['letters']
        assert len(coeff)==(2 if t[2]!=2 else 1) and all(len(x)==32 for x in (mu,scale,*coeff))
    if index==5:assert bytesha(dict(active,recipe=rt.BASE))==projections[tag]['active']
    omitted=restore(model,active,t)
    h=write_json(path,active)
    assert h==bytesha(active)
    return dict(tag=tag,index=index,recipe=t,sha256=h,active=digest({k:v for k,v in active.items() if k!='recipe'}),
         theta=digest(active['theta']),bytes=path.stat().st_size,zlib9=len(zlib.compress(path.read_bytes(),9)),
         tables=digest(active['tables']) if t[0]>=0 else None,letters=digest(active['letters']) if t[0]>=0 else None,
         original=bytesha(model),omitted=omitted)
def exports(model,locked):
    records={}
    for i in locked['frozen']:
        name='XGL-'+str(i)
        row=projection('full',model,i,D/'models'/(name+'.json'))
        records[name]=dict(row,eligible=i in locked['eligible'])
    files={};variants=locked['chosen']
    for tag in parents:
        inp=read(D/'models'/(tag+'.json'))
        assert sha(D/'models'/(tag+'.json'))==read(D/'proof'/(tag+'.json'))['sha256']
        row=projection(tag,inp,variants['M'],D/'active'/(tag+'.json'))
        files[tag]=row
    assert files['full']['sha256']==records['XGL-'+str(variants['M'])]['sha256']
    ha=write_json(D/'active/folds.json',dict(files=files,variant=variants['M'],lock=sha(D/'lock.json')))
    he=write_json(D/'exports.json',records)
    return {name:r['sha256'] for name,r in records.items()},ha,he
