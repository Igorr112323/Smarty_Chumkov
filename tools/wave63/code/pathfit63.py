"""OOF path verification. Restore the exact earlier control weights. No prediction or threshold search."""
import os,sys,re,ast,zipfile,functools,base64,gc,datetime
from collections import Counter
from common63 import *
from continuity63 import source
from admission63 import admission
from spanver import fresh_ranker as fr,claims
from spanver.measurement import hit
from spanver.module import lexical_session
from spanver.evaluate import covered_tokens
import teacherR63,fitD
from factory63 import readmodel
from tools import rule53

def guard(event,args):
    if event.startswith('socket.') or event in ('os.remove','os.rename','os.rmdir','os.system'):
        raise RuntimeError('local append-only checks')
sys.addaudithook(guard)
assert __debug__ and RUN.drive==Path(os.environ['TEMP']).drive=='F:'
SPEC=RUN/'publication/reconciliation'
DEPS=Path(os.environ['W61_PREV'])
PREV=Path(os.environ['W61_CODE'])
KIT=Path(os.environ['KIT63'])
OTHER=RUN.parent/'replay63-01/factory'
VERS=('3.10.11','3.12.14')
PACK={'base':Path(os.environ['W61_ZIP']),'D':KIT.parent/'spanver-0.3.0.zip',
      'Q':KIT/'measured/Q-18651.zip','E2':KIT/'runtime/spanver-0.4.0.zip'}
PL='e596733bc34da661fa14fd8d2b53fee6275c128924a57b43ee56ffd3cf6d5bd5'
BINDINGS=['audit/reference.json','audit/replica62.json','certificates/controls.json',
          'oldref/v7.fits.json','oldref/gkf.fits.json','oldref/full.fits.json',
          'oldref/train.in.z','oldref/model.json.z','oldrun/A/train_L.z','oldrun/A/train_L.json',
          'oldrun/D/training_P.json','oldrun/D/training_P_full.json','oldrun/D/full_P_F.b85',
          'oldrun/D/full_P_lm.json','oldrun/D/P_coords.z','audit/isolation.json','frozen.json',
          'audit/v7_control.z','audit/gkf_control.z','A/training.json','Q/training.json','Q/coords.z','Q/results.json']
PROGRAMS=['pathfit63.py','admission63.py','teacherR63.py','continuity63.py','common63.py',
          'factory63.py','recount63.py','review63.py']
def root(tag):
    assert re.fullmatch('paths63-[a-z0-9]{1,14}',tag)
    path=RUN.parent/tag
    assert path.resolve()==path and path.drive=='F:'
    return path
def add(path,data):
    assert path.drive=='F:' and path.resolve()==path
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f:f.write(data)
    return sha(path)
def bytedigest(b):
    return hashlib.sha256(b).hexdigest()
def registration():
    assert sha(SPEC/'plan.md')==PL
    m=dict(plan=PL,source={p:sha(CODE/p) for p in PROGRAMS},inputs={p:sha(RUN/p) for p in BINDINGS},
           schemes=read(RUN/'Q/training.json')['schemes'],archives={n:sha(p) for n,p in PACK.items()},
           old={p.name:sha(p) for p in [DEPS/'train_detector_ranker.py',DEPS/'models60.py',DEPS/'refit36.py',
             PREV/'fit61.py',PREV/'proof.json',ROOT/'tools/rule53.py',ROOT/'spanver/fresh_ranker.py']},
           dcode=read(RUN/'oldrun/D/training_P.json')['source'],
           python=[sha(Path(os.environ['PY10'])),sha(Path(sys.executable))])
    assert m['archives']['base']=='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
    assert m['archives']['D']=='3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'
    assert m['archives']['Q']=='65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707'
    assert m['archives']['E2']=='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
    assert m['inputs']['frozen.json']=='77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'
    for name,val in m['dcode'].items():
        file=ROOT/'tools/wave62'/name
        if not file.exists():file=ROOT/'spanver'/name
        assert sha(file)==val
    return m
def bind():
    p=SPEC/'registration.json'
    data=read(p)
    assert {k:v for k,v in data.items() if k!='utc'}==registration()
    return sha(p)

def coords(s):return tuple((int(t['start']),int(t['end'])) for t in s)
def funcs(src,names,ns):
    tree=ast.parse(src.read_bytes())
    defs=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    assert set(names)=={f.name for f in defs}
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(src),'exec'),ns)
    return ns
def base_functions():
    assert sha(DEPS/'models60.py')=='cb362cc3f123d536abac60609ad6580a135aa4daa6890fdc27b86a2dad1520b8'
    assert sha(DEPS/'refit36.py')=='d3eddaf4cfc35837e027253d18e50c47030190b4bfa49d1058b8b7bc5a47d847'
    assert sha(PREV/'fit61.py')=='615bf4f5e8057820baef6d72c00fae3d9600222ba9464471dcb626c1dd0f12c1'
    deps=dict(globals())
    deps['fit36']=funcs(DEPS/'refit36.py',{'fit'},dict(np=np))['fit']
    deps['d1']=teacherR63.link()
    deps['D1']=teacherR63.D1
    funcs(DEPS/'models60.py',{'train','local_matrix','style_matrix','predict_forest','encode_a','forest_model'},deps)
    return funcs(PREV/'fit61.py',{'design','inputs'},deps)
def original(f):
    obj=unpack(RUN/'oldref/model.json.z')
    rec=read(RUN/'oldref/full.fits.json')
    assert rec['sha']==sha(RUN/'oldref/model.json.z')
    assert rec['runs'][0]['repeats'][0]['model']==digest(obj)
    out={}
    with zipfile.ZipFile(PACK['base']) as z:
        assert z.testzip() is None
        raw=z.read('spanver/evidence34.py')
        assert raw==(ROOT/'spanver/evidence34.py').read_bytes()
        tree=ast.parse(raw)
        table=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                 and getattr(n.targets[0],'id',None)=='_FAST_FACTORS')
        fast=[[row[c] for row in table if row[c] is not None] for c in range(1,5)]
        assert fast==obj['fast'] and digest(fast)==rec['runs'][0]['repeats'][0]['by_part']['fast']
        ref=json.loads(z.read('spanver/ranker_weights.json'))
        assert bytedigest(z.read('spanver/ranker_weights.json'))=='372691ae7d7a32cb4dd977f67388621450d71bd81b8757397034a44e80dd474d'
        assert digest(ref['candidate'])=='ff6abe1a8b23d808461ba7453464d6ee98771260f6295ae6bbd1c94e2b5c979e'
        policy=json.loads(z.read('spanver/multispan_config.json'))['policy']
        out['base']=dict(fast=digest(fast),lengths=list(map(len,fast)),D1=digest(ref['candidate']),
                         gate=digest(ref['pair']),policy=digest(policy),refit=digest(obj))
    teacher={n:obj[n] for n in ('D1','gate','fast','style')}
    teacher['policy']=policy
    with zipfile.ZipFile(PACK['D']) as z:
        raw=z.read('spanver/compact62.dat')
        cfg=json.loads(zlib.decompress(raw))
        assert cfg['name']=='D-P-25858' and cfg['recipe']==['C','F',1,.075,.075,.45,.4,.3,0]
        cfg['theta']=read(RUN/'oldrun/D/full_P_lm.json')['theta']
        cfg['models']={'DP:F':(RUN/'oldrun/D/full_P_F.b85').read_text('ascii')}
        cfg['teacher']=teacher
        assert zlib.compress(jbytes(cfg),9)==raw
        out['D']=dict(theta=digest(cfg['theta']),model=bytedigest(cfg['models']['DP:F'].encode()),
            teacher=digest(teacher),payload=bytedigest(raw),archive=sha(PACK['D']))
    for name in ('Q','E2'):
        with zipfile.ZipFile(PACK[name]) as z:
            raw=z.read('spanver/compact63.dat')
            cfg=json.loads(zlib.decompress(raw))
            assert cfg['name']=='Q-18651' and cfg['recipe']==[1,3,3,.7,.25,3]
            cfg['weights']={'theta':readmodel('A','full')['theta']}
            assert zlib.compress(jbytes(cfg),9)==raw
            out[name]=dict(theta=digest(cfg['weights']['theta']),payload=bytedigest(raw))
    assert out['Q']==out['E2']
    return out
def checked(tag,mode):
    path=root(tag)
    key=bind()
    p=path/'start.json'
    if mode=='new':
        assert not path.exists()
        add(p,jbytes(dict(reg=key,utc=now(),tag=tag,program=sha(Path(__file__)),versions=VERS)))
    a=read(p)
    assert a['reg']==key and a['tag']==tag and a['program']==sha(Path(__file__))
    gold,v,t,f,grp,rec=source()
    assert rec['schemes']==read(SPEC/'registration.json')['schemes']
    assert len(gold)==551 and len(grp)==533
    prev=read(PREV/'proof.json')
    items=read(RUN/'oldrun/D/training_P.json')['fits']
    assert len(items)==20
    base=base_functions()
    status=original(base)
    lock(path/'full.json',status)
    print('Full input bindings OK',status['base']['lengths'],now(),flush=True)
    fs=unpack(RUN/'oldref/train.in.z')
    assert sha(RUN/'oldref/train.in.z')==prev['train.features']['sha256']
    cache={r['pair_id']:v for r,v in zip(gold,fs,strict=True)}
    assert sha(RUN/'oldrun/A/train_L.z')==read(RUN/'oldrun/A/train_L.json')['sha256']
    lex=unpack(RUN/'oldrun/A/train_L.z')
    ds=fitD.make_dataset(gold)
    mat=fitD.matrix(ds)
    refs=read(RUN/'A/training.json')['training']
    q=read(RUN/'Q/training.json')['training']
    records={}
    for s,assignment in f.items():
        ref=read(RUN/('oldref/'+s+'.fits.json'))
        assert prev[s+'.fits']==ref
        for j in range(5):
            label=s+str(j)
            proof=path/'fit'/(label+'.json')
            num=path/'params'/(label+'.z')
            train,c,test=role(assignment,j)
            ref1=ref['runs'][j]
            first=ref1['repeats'][0]
            assert first==ref1['repeats'][1]
            src=ref1['source']
            if proof.exists():
                old=read(proof)
                assert old['parameters']==sha(num) and old['start']==sha(p)
                assert old['all_61']==first and old['source']==src
                records[label]=sha(proof)
                continue
            print(label,'training',len(train),len(c),len(test),now(),flush=True)
            rows,anc=admission(gold,v,t,train,s,j)
            assert anc['crossings']==0 and anc['rejected_v19']==1218
            x,y,w,g=base['design'](rows,cache)
            assert x.shape==(src['candidates'],57) and int(y.sum())==src['positive']
            assert bytedigest(x.tobytes()+y.tobytes()+w.tobytes())==src['design']
            print(label,'matrix verified',x.shape,now(),flush=True)
            model,h0=base['train'](gold,fs,train)
            assert digest(model)==first['ref60']
            clf=base['d1']['fit'](x,y,w,base['D1'])
            model['D1']=base['d1']['export'](clf)
            model['gate']=base['d1']['fit_pair'](clf,x,g)[0]
            assert digest(model)==first['model'],label
            assert {k:digest(a) for k,a in model.items()}==first['by_part']
            fitted={k:model[k] for k in ('D1','gate','fast','style')}
            del x,y,w,g,rows,model,h0,clf
            gc.collect()
            lm=fitD.language(mat,train)
            extra=fitD.extras(ds,lm['theta'],lex,None)
            arrays=fitD.data_matrices(gold,lex,extra)
            links={}
            for code in 'EF':
                enc,m=fitD.fit_model(arrays,train,code)
                info=dict(scheme=s,fold=j,code=code,train=len(train),test=len(c)+len(test),index_sha=digest(train),
                          sha256=bytedigest(enc.encode()),bytes=len(enc),language=lm)
                assert [info]==[r for r in items if (r['scheme'],r['fold'],r['code'])==(s,j,code)]
                links[code]=info['sha256']
            assert code=='F'
            theta=readmodel('A',label)['theta']
            assert readmodel('A',label,OTHER)['theta']==theta==refs[label]['theta']
            assert q[label]['parent']==refs[label]['sha'] and q[label]['theta']==digest(theta)
            assert q[label]['index']==refs[label]['fit_rows']==digest(train) and q[label]['n_pairs']==len(train)
            obj=dict(base=fitted,model=enc,lm=lm['theta'],theta=theta)
            payload=zlib.compress(jbytes(obj),9)
            if num.exists():assert num.read_bytes()==payload
            else:add(num,payload)
            report=dict(utc=now(),start=sha(p),key=label,assignments=rec['schemes'][s]['sha256'],source=src,all_61=first,
                   ancestors=anc['crossings'],rejects=anc['rejected_v19'],train=digest(train),c=digest(c),t=digest(test),
                   sizes=[len(train),len(c),len(test)],models=links,attention=digest(lm['theta']),theta=digest(theta),
                   parameters=sha(num),components=len(grp),full=sha(path/'full.json'))
            records[label]=add(proof,jbytes(report))
            print('OK',label,records[label],now(),flush=True)
    assert len(records)==10 and len({read(path/'fit'/(key+'.json'))['theta'] for key in records})==10
    done=lock(path/'fit.json',dict(reg=key,utc=now(),start=sha(p),original=sha(path/'full.json'),fits=records,
        validation_calls=0,acceptance_calls=0,semantic_calls=0,measured_predictions=0))
    print('Ten complete fits match previous receipts',sha(path/'fit.json'),flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    if sys.argv[1:]==['register']:
        print('Registered',add(SPEC/'registration.json',jbytes(dict(utc=now(),**registration()))))
    else:
        assert len(sys.argv)==3 and sys.argv[2] in ('new','resume')
        checked(sys.argv[1],sys.argv[2])
