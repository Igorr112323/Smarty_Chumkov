"""Independent process identity and verification of the complete packaged rule."""
from release65 import *
import replay65 as rp
import importlib
PROOFDIR=PACK/'proof'
SIGNATURE='66d92108420ca6651600b964321cb7d745256c0c743a135c24fdafb56b560ce5'
FILE=Path(__file__).resolve()
def pinned(family):
    assert sha(PROOFDIR/'registration.json')==SIGNATURE
    r=read(PROOFDIR/'registration.json')
    assert r['plan']==sha(PROOFDIR/'plan.md')
    for n,h in r['inputs'].items():assert sha(U/n)==h
    signed=U/'signstage'
    assert sha(signed/'registration.json')=='3aa5dd8cb86e494add6526748cf3e0124e9153f0a3665038f2f8fa584d3280d5'
    approval=read(signed/'registration.json')
    assert sha(signed/'plan.md')==approval['plan']
    for path,h in approval['inputs'].items():assert sha(U/path)==h
    assert sha(signed/'entry.json')==read(signed/'control.json')['sha'] and sha(FILE)==read(signed/'entry.json')['controller']
    assert sha(IMPLEMENT)=='1a83342c90247e1d4caff981a8bce63a7421c2680e12895c370bbca13286ae5c'
    s,reg=extension(family)
    return s,dict(inputs=reg,registration=SIGNATURE,script=sha(FILE),family=family)
def params_for(family,label,info,weights):
    return weights['fast'],extended_reader(family).load(label,info,GP_SIG,GP_TAG)
def independent_pred(raw,a,d,family,params,fast):
    component=DEFINITIONS[family][-1]
    selector=importlib.import_module(component[:-3].replace('/','.'))
    assert Path(selector.__file__).resolve()==U/component
    return selector.restore(raw,a,d,params,fast=fast)
def direct_compare(items,reference,testing,info,weights):
    assert len(items)==len(reference)==len(testing)
    params=info['settings'];family=info['family']
    projection=[];diff=Counter();records=[]
    for idx,((a,d),raw,r) in enumerate(zip(items,reference,testing,strict=True)):
        with lexical_session():pred=independent_pred(raw['spans'],a,d,family,params,weights)
        stable(pred,a)
        risk=round(max((s['risk'] for s in pred),default=0.),4)
        main={**raw,'spans':pred,'answer_risk':risk}
        main['meta']=dict(raw['meta'],n_spans=len(pred),reliability=round(1-risk,6),path=raw['meta']['method'],rule_variant=info['method'])
        observed=dict(r,meta={n:v for n,v in r['meta'].items() if n not in ('token_feature_schema','token_feature_means','tokens')})
        if jbytes(main)!=jbytes(observed):
            diff['coordinate']+=independent.tos(pred)!=independent.tos(r['spans'])
            diff['span']+=pred!=r['spans']
            diff['meta']+=main['meta']!=observed['meta']
            diff['any']+=1
        projection.append(observed)
        records.append(independent.tos(pred))
    print('Integrated calls',len(items),'differences',dict(diff),flush=True)
    assert not diff,diff
    return dict(calls=len(items),different=0,full_fields=digest(projection),spans=digest(records),features_separate=True)

def inputs(box,recipe,model,record):
    assert model['base'] and recipe['model']==record['model'] and recipe['fold']==record['label']
    assert not recipe['heads'] and recipe['context_fit']==GP_SIG
    branch=extended_reader(recipe['family'])
    a=branch.load(record['label'],record,GP_SIG,GP_TAG)
    assert recipe['lean_program']==sha(Path(engine.__file__)) and recipe['lean_version']==engine.REG
    assert recipe['route']=='index+request+lazy1+lean2+lean3b+lean4'
    l=recipe['lean4']; prior=recipe['lean3']
    assert all(l[k]==val for k,val in l4.registered().items()) and l['parent']==prior['program']
    assert l['adapter']==prior['adapter']==sha(box/'expanded/spanver/rule53.py')
    assert l['literal']==prior['literal'] and set(l['changes'])==set(l4.CHANGED)
    for path,check in l['changes'].items():
        assert check['before']!=check['after']==sha(box/'expanded'/path)
        if path in prior['changes']:assert prior['changes'][path]['after']==check['before']
    if mandatory(recipe['family']):
        assert set(recipe['facts_fast'])=={'clauses/facts65.py','clauses/resolve65b.py'}
        for path,check in recipe['facts_fast'].items():
            target='spanver/'+Path(path).name
            data=(U/path).read_bytes()
            assert H(data)==recipe['source_hashes'][path]
            moved=accelerate(path,data)
            assert H(moved)==check and nonew(moved,target)==(box/'expanded'/target).read_bytes()
    else:assert 'facts_fast' not in recipe
    assert recipe['lean3']['program']==sha(Path(l3.__file__))
    assert recipe['storage']=='L65a' and recipe['decoder']==sha(U/'lossless/decode65.py')
    assert sha(box/'expanded/spanver/decode65.py')==recipe['decoder']
    assert recipe['semantic']==mandatory(recipe['family'])
    if branch is linear:
        assert recipe['ridge_fit']==linear.RANK and recipe['ridge_weights']==sha(linear.ROOT65/record['label']/'weights.json')
        assert recipe['ridge_active']==digest(a['ridge65'])
    else:assert 'ridge65' not in a and 'ridge_fit' not in recipe
    if branch in (stacked,linear):
        assert recipe['credit_fit']==stacked.CRE and recipe['credit_active']==digest(a['credit65'])
        assert recipe['credit_weights']==sha(stacked.TRAIN/record['label']/'weights.json')
        assert recipe['raw_gfit']==digest(cx.load(record['label'],record,GP_SIG,GP_TAG))
    else:assert 'credit65' not in a and 'credit_fit' not in recipe
    assert digest(a)==recipe['raw_context']
    data=(box/'expanded/spanver/context65.zlib').read_bytes()
    assert H(data)==recipe['scales']['context65']
    assert recipe['scales']['decoded']==recipe['raw_context'] and recipe['scales']['size']==recipe['raw_length']
    assert codec.decode(data,H(data),recipe['raw_context'],recipe['raw_length'])==jbytes(a) and codec.encode(jbytes(a))==data
    assert sha(cx.GDIR/GP_TAG/record['label']/'active.json')==recipe['active_weights']
    assert recipe['fast']==record['part']['fast'] and recipe['D1']==record['part']['D1'] and recipe['gate']==record['part']['gate']
    assert sha(box/'base/fast.json')==record['part']['fast']
    assert digest(model['base']['fast'])==record['part']['fast']
    return dict(manifest=sha(box/'base/OOF-SHA256.txt'),fast=sha(box/'base/fast.json'))
def demo(source,expected,tag):
    assert re.fullmatch('i[a-z0-9]+',source) and re.fullmatch('[a-z][a-z0-9]+',tag)
    d=EXT/source;box=d/'copy-1'
    assert sha(d/'complete.json')==expected
    r=read(d/'complete.json')['receipt']
    assert r==read(box/'receipt.json') and sha(box/'spanver-0.2.3+rule53.zip')==r['zip']
    family=r['recipe']['family']
    s,control=pinned(family)
    assert r['recipe']['index']==s['fixed']
    data=fiction()
    out=PROOFDIR/('demo-'+tag)
    start=once(out/'start.json',dict(utc=now(),pack=r['zip'],source=expected,inputs=control,synthetic=True,
             count=len(data),scenarios=digest(data)))
    model,info=get_weights('full',{})
    layout=inputs(box,r['recipe'],model,info)
    fast=params_for(family,'full',info,model['base'])
    records={};outputs={}
    for ver in VERSIONS:
        ref=pathrun.run(box/'base',layout,ver,data)
        real=candidate(box,ver,data,r)
        raw=ref.pop('outputs');cur=real.pop('outputs')
        outcomes=direct_compare(data,raw,cur,r['recipe'],fast)
        outputs[ver]=cur
        records[ver]=once(out/(ver+'.json'),dict(utc=now(),raw=ref,actual=real,checked=outcomes,digest=digest(cur)))
    paired=compare_env(outputs)
    print('Demo',once(out/'complete.json',dict(start=start,utc=now(),runs=records,comparison=paired)),paired,flush=True)
def initial(family,tag):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    s,record=pinned(family)
    out=PROOFDIR/tag
    print('Prepared',family,tag,once(out/'start.json',dict(utc=now(),params=record,choices=s['nested'],common=s['fixed'],
                  expected=4408,roles=['C','T'],labels=FOLDNAMES)),flush=True)
def folder_info(tag,key):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    out=PROOFDIR/tag
    assert sha(out/'start.json')==key
    r=read(out/'start.json')
    family=r['params']['family']
    s,record=pinned(family)
    assert record==r['params'] and s['nested']==r['choices'] and s['fixed']==r['common']
    return out,family,s,read(U/family/'a1/complete.json')['methods']
def single(tag,key,label,g,folds):
    out,family,s,methods=folder_info(tag,key)
    assert label in FOLDNAMES
    scheme,k=parts(label)
    a,c,t=role(folds[scheme],k)
    assert len(a+c+t)==len(g)==551 and not set(a)&set(c+t) and not set(c)&set(t)
    data=[(g[i]['model_output'],g[i]['document_text']) for i in c+t]
    model,info=get_weights(label,folds)
    fast=params_for(family,label,info,model['base'])
    folder=out/label
    indices={'fixed':s['fixed'],'nested':s['nested'][scheme][k]}
    begin=once(folder/'start.json',dict(utc=now(),launch=key,label=label,indices=indices,
                           proof=sha(U/'refit/first'/label/'complete.json'),model=info['model'],counts=[len(a),len(c),len(t)]))
    print('Begin',label,indices,begin[:16],now(),flush=True)
    orig=clean()
    boxes={};layouts={}
    for mode,idx in indices.items():
        box=folder/mode;box.mkdir()
        _,_,r,_=assembly(family,idx,label,folds,box,orig)
        layouts[mode]=inputs(box,r['recipe'],model,info)
        boxes[mode]=(box,r)
    assert layouts['fixed']==layouts['nested']
    lane=rp.LANE/label
    audit=read(lane/'complete.json')
    assert sha(lane/'complete.json')==read(rp.LANE/'complete.json')['reports'][label]
    assert audit['layout']['manifest']==layouts['fixed']['manifest']
    stats={};outputs={mode:{} for mode in indices}
    totals={}
    for ver in VERSIONS:
        ref=pathrun.run(folder/'fixed/base',layouts['fixed'],ver,data)
        raw=ref.pop('outputs')
        prior=read(lane/(ver+'.json'))
        assert sha(lane/(ver+'.json'))==audit['reports'][ver] and digest(raw)==prior['digest']
        observed={};totals[ver]={}
        for mode,(box,r) in boxes.items():
            assert r==read(box/'receipt.json') and sha(box/'spanver-0.2.3+rule53.zip')==r['zip']
            real=candidate(box,ver,data,r)
            cur=real.pop('outputs')
            checked=direct_compare(data,raw,cur,r['recipe'],fast)
            outputs[mode][ver]=cur
            ident='rule53-'+family+('-nested' if mode=='nested' else '-'+str(indices[mode]))
            if mode=='fixed' and indices[mode]==0:ident='rule53'
            counts={}
            for section,ids,rows in [('C',c,cur[:len(c)]),('T',t,cur[len(c):])]:
                p=[r0['spans'] for r0 in rows]
                fresh=score([g[i]for i in ids],p)
                previous=methods[ident][scheme+'.'+section]['details'][k]
                assert fresh==previous,(label,mode,ver,section)
                counts[section]=fresh
            observed[mode]=dict(artifact=sha(box/'receipt.json'),zip=r['zip'],manifest=r['manifest'],
                                product=real,checks=checked,digest=digest(cur),counts=counts)
            totals[ver][mode]=counts
        stats[ver]=once(folder/(ver+'.json'),dict(utc=now(),source=begin,raw=ref,raw_hash=digest(raw),modes=observed))
        print('API',label,ver,len(raw),stats[ver][:16],now(),flush=True)
    assert totals[VERSIONS[0]]==totals[VERSIONS[1]]
    comparison={mode:compare_env(results) for mode,results in outputs.items()}
    status=once(folder/'complete.json',dict(utc=now(),start=begin,reports=stats,compare=comparison,raw=2*len(data),each=2*len(data),
                selectors=4*len(data),counters=8,signatures=digest(totals[VERSIONS[0]])))
    print('Verified',label,status,now(),flush=True)
def batch(tag,key,*labels):
    folder_info(tag,key)
    assert labels and len(labels)==len(set(labels)) and set(labels)<=set(FOLDNAMES)
    g,_,folds,_,_=train_only()
    for label in labels:single(tag,key,label,g,folds)
def finalize(tag,key):
    out,family,s,methods=folder_info(tag,key)
    proof={};c=0;fc=0;means=0.
    cases={};sizes=[]
    for label in FOLDNAMES:
        scheme,k=parts(label)
        d=out/label;final=read(d/'complete.json')
        assert final['start']==sha(d/'start.json') and read(d/'start.json')['launch']==key
        proof[label]=sha(d/'complete.json')
        assert final['raw']==final['each'] and final['selectors']==2*final['each']
        c+=final['raw']
        for ver in VERSIONS:
            assert sha(d/(ver+'.json'))==final['reports'][ver]
            r=read(d/(ver+'.json'))
            assert r['source']==final['start']
            for mode,e in r['modes'].items():
                assert sha(d/mode/'receipt.json')==e['artifact'] and sha(d/mode/'spanver-0.2.3+rule53.zip')==e['zip']
                assert not e['checks']['different'] and not final['compare'][mode]['different']
                means=max(means,final['compare'][mode]['token_mean_max'])
                fc+=e['product']['scalar_features']
                ident='rule53-'+family+('-nested' if mode=='nested' else '-'+str(s['fixed']))
                if mode=='fixed' and s['fixed']==0:ident='rule53'
                for section,total in e['counts'].items():
                    mark=scheme+'.'+section
                    assert total==methods[ident][mark]['details'][k]
                    name=ident+'/'+mark+'/'+ver
                    cases.setdefault(name,[]).append(total['total'])
        sizes.append(read(d/'fixed/receipt.json')['bytes'])
    assert len(cases)==16
    sig={}
    for name,rows in cases.items():
        ident,mark,_=name.split('/')
        assert rows==methods[ident][mark]['folds']
        total=list(map(sum,zip(*rows,strict=True)))
        assert total==methods[ident][mark]['total']
        sig[name]=total
    assert c==4408
    print('All folds',once(out/'complete.json',dict(utc=now(),source=key,folds=proof,family=family,raw=c,each=c,integrated=c*2,
           scalar_count=fc,mean_max=means,fixed_zip_bytes=sizes,totals=sig,comparisons=len(cases)*5)),c,fc,means,now(),flush=True)
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    {'demo':demo,'start':initial,'run':batch,'finish':finalize}[cmd](*args)
