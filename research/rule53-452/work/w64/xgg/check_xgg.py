"""Replay the locked XGG outputs from only in-memory approved training inputs."""
from pathlib import Path
import sys,hashlib,json,math,re
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg') and sys.flags.isolated and sys.flags.no_site
assert sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D/'core'))
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
def raw(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(raw(x)).hexdigest()
def silent_equivalence(rt,storage,answer,research,predictors):
    from spanver import xz64 as z
    from spanver import xgd64 as gd
    (blocks,op,records),(stories,coding),doc=storage
    assert len(blocks)==len(records)==len(stories)==1
    pair,ev=blocks[0]
    sample=rt.xm.sample64(answer,pair,ev,research)
    coords=pair[0]['coords']
    features=rt.vector(sample[2],records[0][1])
    numerical=digest(features)
    active={}
    for j,m in predictors.items():
        recipe=m['recipe']
        k,h=recipe[:2]
        if k<0 and h<8:
            current=z.one64(sample,coords,stories[0],coding,op,records[0],dict(m,recipe=gd.CONTROL[h]))
        else:
            current=rt._short(sample,coords,op,records[0],m,lambda:coding)
        active[j]=rt.xm.sem_apply(current,op)
    return active,numerical

def main():
    ver=sys.version.split()[0]
    assert ver in ('3.10.11','3.12.14')
    for file,h in read('start.json')['inputs'].items():assert sha(D.parent/file)==h
    from spanver import xgg64 as rt
    assert Path(rt.__file__).resolve()==D/'core/spanver/xgg64.py'
    menu=read('menu.json')['menu'];lock=read('lock.json')
    report=read('results.json');trained=read('training.json')['folds']
    active=read('active/folds.json')
    assert sha('lock.json')==report['lock']==active['lock']
    assert sha('training.json')==lock['training'] and sha('start.json')==lock['start']
    expected=read('local/coords.json')
    assert sha('local/coords.json')==report['local_coords']
    payload=json.load(sys.stdin);data=payload['data'];assignment=payload['splits']
    assert len(data)==551 and assignment==read('local/fold-indices.json')['splits']
    assert sha('menu.json')==read('start.json')['menu'] and raw(menu)==raw(rt.menu64())
    outputs={};count=direct=tokens=0
    ch=hashlib.sha256();features=hashlib.sha256()
    choice=lock['chosen']['M']
    # Reuse input-only preparation across all four panels. The direct path below always starts from strings.
    prepared=[rt.prep64(doc,answer) for doc,answer in data]
    for scope,names in expected.items():
        scheme,side=scope.split('.')
        models=[];compact=[];recipes=[]
        for k in range(5):
            tag=scheme+str(k)
            full='models/'+tag+'.json'
            minimal='active/'+tag+'.json'
            assert sha(full)==trained[tag]['sha256'] and sha(minimal)==active['files'][tag]
            base=read(full)
            variants={}
            for name in names:
                j=lock['nested'][name[-1]][scheme][k] if name.startswith('nested') else int(name)
                variants[name]=rt.active_model(base,menu[j])
                assert not {'teacher','gg','dictionary'}&variants[name].keys()
            assert raw(variants[str(choice)])==raw(read(minimal))
            models.append(base);compact.append(variants)
        coords={key:[] for key in names}
        for i,(doc,answer) in enumerate(data):
            k=(assignment[scheme][i]-int(side=='C'))%5
            storage=prepared[i]
            profiles,op=rt.generate64(answer,storage,models[k])
            projection,x=silent_equivalence(rt,storage,answer,models[k],compact[k])
            features.update(x.encode())
            for key,rows in names.items():
                recipe=compact[k][key]['recipe']
                values=rt.decide64(profiles,op,recipe)
                assert all(type(a)==type(b)==int and 0<=a<=b<len(answer) for a,b in values)
                assert tuple(map(tuple,rows[i]))==values==projection[key],(scope,k,key,'projection mismatch')
                coords[key].append(values)
                count+=1
            exact=compact[k][str(choice)]
            assert rt.infer64(doc,answer,exact)==coords[str(choice)][-1]
            q,v=rt.infer_features64(doc,answer,exact)
            assert q==coords[str(choice)][-1]
            direct+=1
            ref=tuple(t for (b,_),e in storage[0][0] for t in rt.xx.ground.channels(b['lm'],models[k]['theta']))
            assert v==ref and len(v)==len(re.findall(r'\S+',answer))
            assert all(len(vec)==5 and all(math.isfinite(y) for y in vec) for vec in v)
            tokens+=len(v)
            ch.update(raw(v))
            if (i+1)%200==0:print('XGG',ver,scope,'checked',i+1,file=sys.stderr,flush=True)
        for key,seq in coords.items():
            outputs[scope+'|'+key]=digest(seq)
            assert outputs[scope+'|'+key]==report['metrics'][scope][key]['coords']
        print('XGG isolated',ver,scope,count,direct,file=sys.stderr,flush=True)
    assert direct==2204 and tokens==20836*4 and count==2204*(len(lock['frozen'])+2)
    final=read('full.json');full=read('models/full.json');reduced={}
    assert sha('models/full.json')==final['complete_train']['sha256']
    for name,h in final['models'].items():
        path='models/'+name+'.json'
        i=int(name.split('-')[1])
        assert sha(path)==h and raw(read(path))==raw(rt.active_model(full,menu[i]))
        reduced[i]=read(path)
    # Full-fit projections are checked for equality only, never scored against training labels.
    parity=0
    for (doc,answer),storage in zip(data,prepared,strict=True):
        prof,op=rt.generate64(answer,storage,full)
        projected,_=silent_equivalence(rt,storage,answer,full,reduced)
        assert rt.infer64(doc,answer,reduced[choice])==projected[choice]
        for i,p in projected.items():assert p==rt.decide64(prof,op,menu[i])
        parity+=1
        if parity%200==0:print('XGG',ver,'full-fit projection',parity,file=sys.stderr,flush=True)
    assert parity==551 and not {'scipy','numpy','torch','sklearn','xgg_evidence','transformers'}&sys.modules.keys()
    result=dict(python=ver,equal=count,tested=count,active_models=count,full_active_models=parity*len(reduced),
             direct=direct,feature_calls=direct,tokens=tokens,final_training_parity=parity,coordinates=digest(outputs),
             details=outputs,numeric_channels=ch.hexdigest(),numerical_features=features.hexdigest(),
             isolated=True,runtime=sha('core/spanver/xgg64.py'))
    print(json.dumps(result,allow_nan=False))
if __name__=='__main__':main()
