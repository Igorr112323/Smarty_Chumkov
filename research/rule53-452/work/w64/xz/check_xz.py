"""Independent XZ fold checks with authorized train inputs only. No third-party packages."""
from pathlib import Path
import sys,re,json,hashlib,math,os
if not __debug__:raise RuntimeError('Run without optimization')
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xz')
sys.path.insert(0,str(D/'transport'))

def read(path):return json.loads((D/path).read_bytes())
def sha(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def encoded(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(encoded(x)).hexdigest()
def save(name,obj):
    path=D/name
    assert path.parent==D and path.resolve()==path
    data=encoded(obj)+b'\n'
    if path.exists():assert path.read_bytes()==data
    else:
        with path.open('xb') as f:
            assert f.write(data)==len(data)
            f.flush()
            os.fsync(f.fileno())
    assert path.read_bytes()==data

def main():
    assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and not sys.stdin.isatty()
    version=sys.version.split()[0]
    assert version in ('3.10.11','3.12.14')
    start=read('start.json')
    for file,h in start['inputs'].items():assert sha(D.parent/file)==h
    from spanver import xz64 as rt
    from spanver.entry63 import _lib_ground as ground
    assert Path(rt.__file__).resolve()==D/'transport/spanver/xz64.py'
    assert sha('menu.json')==start['menu']
    menu=read('menu.json')['menu'];lock=read('lock.json')
    report=read('results.json');trained=read('training.json')['folds']
    assignment=read('local/fold-indices.json')['splits'];active=read('active/folds.json')
    assert sha('lock.json')==report['lock']==active['lock']
    assert sha('training.json')==lock['training'] and sha('start.json')==lock['start']
    expected=read('local/coords.json')
    assert sha('local/coords.json')==report['local_coords']
    data=json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    assert len(data)==551 and len(assignment)==2
    outputs={};count=direct=tokens=0
    channels=hashlib.sha256()
    representations=hashlib.sha256()
    choice=lock['chosen']['M']
    for scope,names in expected.items():
        scheme,side=scope.split('.')
        model=[];compact=[]
        for k in range(5):
            tag=scheme+str(k)
            full='models/'+tag+'.json'
            minimal='active/'+tag+'.json'
            assert sha(full)==trained[tag]['sha256'] and sha(minimal)==active['files'][tag]
            model.append(read(full));compact.append(read(minimal))
            assert encoded(rt.active_model(model[-1],menu[choice]))==encoded(compact[-1])
        coords={key:[] for key in names}
        for i,(doc,answer) in enumerate(data):
            k=(assignment[scheme][i]-int(side=='C'))%5
            storage=rt.prep64(doc,answer)
            stories=rt.describe64(doc,answer,storage)
            profiles,op=rt.generate64(answer,storage,stories,model[k])
            assert len(profiles)==1
            pair,events=storage[0][0]
            sample=rt.xm.sample64(answer,pair,events,model[k])
            for key,rows in names.items():
                option=lock['nested'][key[-1]][scheme][k] if key.startswith('nested') else int(key)
                values=rt.decide64(profiles,op,menu[option])
                assert all(type(x)==type(y)==int and 0<=x<=y<len(answer) for x,y in values)
                assert tuple(map(tuple,rows[i]))==values,(scope,k,key,'mismatch')
                minimal=rt.active_model(model[k],menu[option])
                assert rt.xm.sem_apply(rt.one64(sample,pair[0]['coords'],stories[0][0],stories[1],op,storage[2][0],minimal),op)==values
                coords[key].append(values)
                count+=1
            assert rt.infer64(doc,answer,compact[k])==coords[str(choice)][-1]
            q,v=rt.infer_features64(doc,answer,compact[k])
            assert q==coords[str(choice)][-1]
            direct+=1
            blocks=storage[0]
            reference=tuple(t for (b,_),e in blocks for t in ground.channels(b['lm'],model[k]['theta']))
            assert v==reference and len(v)==len(re.findall(r'\S+',answer))
            assert all(len(vec)==5 and all(math.isfinite(y) for y in vec) for vec in v)
            tokens+=len(v)
            channels.update(encoded(v))
            representations.update(encoded(rt.text_features(sample,stories[0][0],stories[1],op,model[k])))
        for key,seq in coords.items():
            outputs[scope+'|'+key]=digest(seq)
            assert outputs[scope+'|'+key]==report['metrics'][scope][key]['coords']
        print('XZ independent',version,scope,count,direct,flush=True)
    assert direct==2204 and tokens==20836*4 and count==2204*(len(lock['frozen'])+2)
    final=read('full.json')
    raw=read('models/full.json')
    assert sha('models/full.json')==final['complete_train']['sha256']
    compact_final={}
    for name,h in final['models'].items():
        path='models/'+name+'.json'
        i=int(name.split('-')[1])
        assert sha(path)==h and encoded(read(path))==encoded(rt.active_model(raw,menu[i]))
        compact_final[i]=read(path)
    # Export parity on the training inputs only. No metric or label is read here.
    standalone=read('models/XZ-'+str(choice)+'.json')
    parity=0
    for doc,answer in data:
        storage=rt.prep64(doc,answer)
        stories=rt.describe64(doc,answer,storage)
        prof,op=rt.generate64(answer,storage,stories,raw)
        assert rt.infer64(doc,answer,standalone)==rt.decide64(prof,op,menu[choice])
        pair,events=storage[0][0]
        sample=rt.xm.sample64(answer,pair,events,raw)
        for i,m in compact_final.items():
            assert rt.xm.sem_apply(rt.one64(sample,pair[0]['coords'],stories[0][0],stories[1],op,storage[2][0],m),op)==rt.decide64(prof,op,menu[i])
        parity+=1
    assert parity==551 and not {'scipy','numpy','torch','sklearn'}&sys.modules.keys()
    result=dict(python=version,equal=count,tested=count,active_models=count,
             full_active_models=parity*len(compact_final),motif_code=sha('transport/spanver/motifs64.py'),
             coding=sha('transport/spanver/coding64.py'),locator=sha('transport/spanver/xx64.py'),direct=direct,feature_calls=direct,tokens=tokens,
             final_training_parity=parity,coordinates=digest(outputs),details=outputs,numeric_channels=channels.hexdigest(),
             numerical_features=representations.hexdigest(),isolated=True,runtime=sha('transport/spanver/xz64.py'))
    save('standalone-'+version+'.json',result)
    print('XZ verifier',version,count,direct,tokens,parity,flush=True)
if __name__=='__main__':main()
