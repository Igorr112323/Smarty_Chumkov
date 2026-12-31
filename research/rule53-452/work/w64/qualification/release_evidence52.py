"""R52 uses original R45 checks, restricted to L48 XGP-196. L46 stays on R45."""
from qpaths64 import *
from sealinputs64 import add,portable,recheck
import release_evidence45 as old
from release_evidence45 import LIMIT,VERSION,MUTABLE,pathcheck,identity,record,formats,inventory,shell,generation,exe_stage
import admit52
import synthetic48c
BIND={'R52':('control-a','b4ad2f03c16ae1954b74f1efbbafa1c923f86ec892b8d36b175d11605d769820', 'ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762','adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e')}
REFS={'XGP-196':('techgp48a','L48')}
KNOWN={
  "runtime/release52/trusted-checks.txt":"ba23374d9bc362550d5c464ced082913aa3616a41430407a5101aa2d1701f508",
  "runtime/release52/bind52b.py": "4ca23f1570ea54d9ca3445c71a0cb46d54bd916ba5b8459ff0038cb535e30b72",
  "runtime/release52/container52b.py": "490f5bd3f1629664284a7db20495cac25866063ca7b34535ac82b4ae203c9486",
  "runtime/release52/native52.py": "407ce36d3b18753e6f43e1d1563b6ff06399e59219b7fcb1c9c8da12eb3e0580",
  "runtime/release52/nativebuild52.py": "a59697667b0858763c0273808862dc74acd5d3c35fc2cf4e5ec3658bda93492b",
  "runtime/release52/plan.md": "ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762",
  "runtime/release52/registration.json": "392a63c549c4b48b628cbe3419386fe7cfbdd437675b5c20e24e437957899056",
  "runtime/release52/release52b.py": "adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e",
  "runtime/release52/win52.py": "356bf7717a15f5b4ab86256e03083b0da1cb54e9195def98da0ae4fb8f26b016",
  "runtime/release52/control-a/summary.json": "b4ad2f03c16ae1954b74f1efbbafa1c923f86ec892b8d36b175d11605d769820",
  "runtime/release52/control-a/inputs/XGP-196.json": "e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8",
  "runtime/release52/control-a/inputs/XGO-5.json": "67490193babd43324b2d517ae40a4fbcb88646108dd7fc55a25c4bad21a14661",
  "qualification/synthetic48c.py": "b550a7518987f484f434f2f4106caf74f4d470c256c0d8d36641868e3a1cf76e",
  "qualification/admit52.py": "5164082e97bee6bd6714a48be75e74faf961b5c9aac08395d5fb0e978e862416",
  "qualification/admit52/fold48a.json": "8b901569520dc4104bc8cf0cc8b306124428e4f47e0bc0338fc0c62e76714e79"
}
def anchor(pins,g,name,bindings=BIND):
    area=generation(g)
    sub,summary,plan,controller=bindings[g]
    ctrl=area/sub
    add(pins,area/'plan.md',plan)
    add(pins,area/('release'+g[1:]+'b.py'),controller)
    s=record(pins,ctrl/'summary.json',summary)
    assert s['generation']==g and s['plan']==plan and s['schema']=='release-control.2'
    for tag in ('release_built','executed','measured','accepted'):assert s[tag] is False
    admission=s['methods'][name]
    assert admission['unchanged'] and all(admission['rejected'].values()) and len(admission['rejected'])>=10
    inp=identity(pins,admission['input'],ctrl/'inputs'/(name+'.json'))
    t=record(pins,inp)
    assert not t['acceptance'] and not t['approved_build']
    assert t['generation']==g and t['schema']=='release-input.2' and t['procedure']==plan and Path(t['root'])==area
    assert t['method']==name==t['configuration']['method']
    assert admission['source_count']=={k:len(v) for k,v in t['sources'].items()}
    assert all(t['environment'][k+'_limit']==n for k,n in LIMIT.items())
    assert t['environment']['native_epoch']==1798243200
    for seq in [*t['sources'].values(),t['engineering']['controls']]:
        for item in seq:identity(pins,item)
    q=t['configuration']
    assert q['model_json']==admission['model_json']
    assert g=='R52' and name in REFS and source_check(pins,name,q,t,sha(inp))
    m=W/name.split('-')[0].lower()
    add(pins,m/'models'/(name+'.json'),q['full'])
    assert read(m/'full.json')['models'][name]==q['full']
    a=record(pins,identity(pins,admission['audit']))
    shell(a['shell'])
    assert a['rejected']==admission['rejected']
    tech=identity(pins,admission['existing_zip'])
    files,cfg,info=envelope(tech,t['engineering']['zip'])
    formats(cfg,files,info,q,False)
    inv=a['technical']
    assert inv['zip']==admission['existing_zip']
    receipt=inventory(pins,inv,files,info,False)
    assert receipt['demo'] is True and receipt['zip']==t['engineering']['zip']
    assert receipt['name']=='TECH-'+name and receipt['reduction']['active']==q['active']
    return t,files,cfg,info,sha(inp)
def stage(pins,g,method,phase,sub,expected,source,bindings):
    assert re.fullmatch('[a-zA-Z0-9_-]+',sub) and phase in LIMIT
    out=generation(g)/sub
    assert not (out/'failure.json').exists()
    add(pins,out/'input.json',source)
    reg=record(pins,out/'registered.json')
    assert reg['operation']==phase and reg['method']==method and reg['plan']==bindings[g][2]
    assert reg['input_sha256']==source and reg['build_version']==VERSION
    identity(pins,reg['script'],generation(g)/('release'+g[1:]+'b.py'))
    a=record(pins,out/'summary.json',expected)
    assert a['method']==method and a['input_sha256']==source and a['schema']=='release-'+phase+'.2'
    assert a['version']==VERSION and a['generation']==g
    assert a['identical_rebuild'] and len(a['copies'])==2
    assert a[phase+'_pass'] and a['bytes']<=a['limit']==LIMIT[phase]
    for tag in ('executed','accepted','measured'):assert a[tag] is False
    return out,a
def zip_stage(pins,product,spec,bindings=BIND):
    g=spec['generation'];name=product['name']
    t,old,tech,prior,source=anchor(pins,g,name,bindings)
    q=t['configuration']
    out,a=stage(pins,g,name,'zip',spec['zip'],spec['zip_summary'],source,bindings)
    assert a['identical_metadata']
    path=out/'build-1/spanver-0.4.1.zip'
    assert path==BASE/product['zip'] and a['zip']==product['zip_sha256']
    files,cfg,info=envelope(path,a['zip'])
    assert set(old)==set(files) and {k for k,v in files.items() if v!=old[k]}==MUTABLE
    assert a['bytes']==info['bytes']==product['zip_bytes'] and product['zip_ok']
    formats(tech,files,info,q,True)
    assert product['weights']==q['full'] and product['active']==info['plugin_model']
    assert product['config']==info['model_json'] and product['envelope']==q['model_json']
    assert a['theta']==q['theta'] and a['manifest']==info['sha_list'] and a['web']==q['web']
    assert a['asset']==t['engineering']['resource']==H(files['spanver/runtime64.z'])
    assert a['product']==info['product'] and a['model_json']==q['model_json'] and a['model_packed']==info['model_resource']
    for i,item in enumerate(a['copies'],1):
        tag='build-'+str(i);folder=out/tag
        z=identity(pins,item['zip'],folder/path.name)
        assert z.read_bytes()==path.read_bytes()
        rp=identity(pins,item['receipt'],folder/'receipt.json')
        assert sha(rp)==a['copies'][0]['receipt']['sha256']
        inv=record(pins,identity(pins,item['inventory'],folder/'inventory.json'))
        details=inventory(pins,inv,files,info,True)
        assert inv['receipt']==item['receipt'] and inv['zip']==item['zip']
        assert details['identical_rebuild'] and details['name']==name and not details['demo']
        assert details['reduction']==q['reduction'] and inv['manifest']==item['manifest']==info['sha_list']
        bind=details['release'+g[1:]]
        assert bind['generation']==g and bind['input']==source and bind['engineering']==prior['zip_sha256']
        assert bind['procedure']==bindings[g][2] and set(bind['delta'])==MUTABLE
        att=record(pins,out/('attempt-'+str(i)+'.json'))
        assert att['sha256']==a['zip'] and att['bytes']==a['bytes']
        assert att['meta']==read(out/'attempt-1.json')['meta']
        res=record(pins,identity(pins,item['streams'],out/(tag+'-streams.json')))
        assert res==item['shell']
        shell(res)
        for k,v in files.items():add(pins,out/'streams'/tag/k,H(v))
    product.update(input_sha256=source,generation=g,build_summary=spec['zip_summary'],manifest=info['sha_list'],
         zip_rebuilt=True,release_technical=prior['zip_sha256'],packed_active=q['active'],mode=q['mode'])
    return out,a

def source_check(pins,name,q,t,source):
    assert name=='XGP-196' and q['mode']=='L48' and q['placement']=='full'
    for rel,sig in KNOWN.items():add(pins,W/rel,sig)
    assert source==KNOWN['runtime/release52/control-a/inputs/XGP-196.json']
    assert sha(D/'admit52/fold48a.json')=='8b901569520dc4104bc8cf0cc8b306124428e4f47e0bc0338fc0c62e76714e79'
    fold=record(pins,D/'admit52/fold48a.json')
    for rel,d in fold['pinned'].items():add(pins,BASE/rel,d)
    report=admit52.folds(pins,'d22a460587011306825fac541efd28fc71ae71a21aaf217dae5a04be23ba3e0f')
    assert jbytes(report)==jbytes(fold['report']) and report['transfers']==4408
    synthetic48c.invented(pins)
    former=read(W/'runtime/release45/control-b/inputs/XGP-196.json')
    a=former['configuration']
    for field in ('method','full','active','plugin_model','schema','model_json','theta','recipe','limits','calibration',
         'long','web','edits','legacy_edits','reduction','version'):
        assert a[field]==q[field],field
    ref=t['engineering']
    z=report['model']
    assert z['zip_sha256']==ref['zip']==admit52.TECH and z['product']==ref['product']
    assert z['model_resource']==ref['model_packed'] and z['model_decoded']==ref['model_json']
    assert ref['resource']==former['engineering']['resource']
    return True
def test(label):
    assert re.fullmatch('[a-zA-Z0-9]+',label)
    p={}
    t,files,cfg,info,k=anchor(p,'R52','XGP-196')
    add(p,Path(__file__).resolve())
    recheck(p)
    print('R52 engineering and fold control',len(p),write_json(D/'admit52'/(label+'.json'),
       dict(method='XGP-196',input=k,technical=info['zip_sha256'],client=sha(W/'clients48/manifest.json'),
          pinned=p,executed=False,accepted=False)))
if __name__=='__main__':test(*sys.argv[1:])
