"""Verify L47 -> L48 and all per-fold reports from disk. No detector execution."""
from qpaths64 import *
from sealinputs64 import portable,add,recheck
import release_evidence45 as ev

TECH='4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5'
RECEIPT='467e18cee5c9009f27b53ece0d44288a6b810ddc8f4adef13202772a2a1a299d'
METHOD='XGP-196'
RUN='techgp48a'
L48=W/'runtime/light48/second/L48'
ADMIT=D/'admit52'
CLIENT=W/'clients48'
LOCKS={
  'qualification/admit52/plan.md':'68d5546f76571a2a9014c4b1f095de471250aff7ab37894bfce430a78828003d',
  'qualification/admit52/registration.json':'3f44b24d46e1c490e8de6ff28001368cde37f90eb04dd21246e7d1143b77647f',
  'qualification/port48/plan.md':'fee281fb899617cede8e2381bffe9132868490d3e896ecda67823b436e3be020',
  'qualification/port48/registration.json':'acfbcd9de1a17c7e94c330d21807d03aabcd8aa7a9e08de5a3110b3da51ae6fe',
  'qualification/comparison45.py':'f82b1af801614af33e3d686dba4e77d3dc7676605a77a829ec71221faf1ce08c',
  'qualification/release_evidence45.py':'922e0c8673e186d73e28afc56b09e68ab7069058c94a3be55ef6f3e03dc5d4de',
  'qualification/seal64.py':'ba162ff1fdeaca73b505779a74e1989efb6a4eb1d8fb3da3f2e6f4bc5f6c7ff3',
  'qualification/portable/officialgo01/complete.json':'7f3c0c2e508166e736888bcb6fe807ba08c6339d7f53cbe9db60a00323737fc6',
  'review/closing64/plan.md':'b8ebae688bb19f176d28ab84f0c7356f6b79e6666f8fad0e4064333f2e443a87',
  'review/closing64/registration.json':'630cd3681b7de7da2e0db1c9feed38f60cbd2cef121392a2a438ed8eaa67d5ff',
  'review/closing64/aggregate64.py':'6fd87bb28f678fed26ee61a2d4259143bb880d6b0f3d9d57c4ea30b5736197af',
  'clients48/gate48.py':'0ee0addb0906d5027542c730d63c364d65abf388ff0c699325b396ad126d22d9',
  'clients48/manifest.json':'2e8d0a90666d72dd515278d4a8ed98410249b778dedccb9f0e82fed2705ada85',
  'clients48/admissions.json':'3dba6b9cffe1bcc5e80849c9543d2437723d19786a49b81ff846f580056b4c9c',
  'runtime/light48/second/L48/selected.json':'4e3e5bc403f63202692b3f8d10f4db94de7c380d5283f00b9dd7377f25a27bb1',
  'runtime/light48/second/L48/full/L48-streams.json':'88759f074a9265649ec2e098d67d7a8ace1a0f494045af7016e71b0b8d72ff2d',
  'runtime/hot50/SHA256SUMS':'5be218a65deb132f0d402d248e1ce1165f09f04350d1f2e46608a1006cf3e227',
  'runtime/hotplug49/SHA256SUMS':'759b85a099ce5975f4a0884b2d11561a06b7002dc87ac66c354224382d634bf3',
  'runtime/share51/SHA256SUMS':'4d2de50e896722310ab5a6f11f208a804f86e41d5579b39f1ee8812e9876e681'
}
DELTA={'SHA256SUMS.txt','spanver/entry63.py','spanver/plugin64.py','spanver/product.py',
       'spanver/ranker_weights_v26.zlib','spanver/tree_model.py',
       'spanver/__pycache__/product.cpython-310.pyc','spanver/__pycache__/product.cpython-312.pyc'}
def material(p):
    add(p,Path(__file__).resolve())
    for rel,h in LOCKS.items():
        f=W/rel
        add(p,f,h)
        if f.name=='SHA256SUMS':
            for l in f.read_text('utf8').splitlines():
                s,n=l.split('  ',1)
                g=f.parent/n
                assert f.parent==g.resolve().parent or f.parent in g.resolve().parents
                add(p,g,s)
    x=ev.record(p,OUT/'compactopen/proof.json','8d9a7093a703e17546631231d8140df48ab82b4062350c17c54ed3d8bfbd2317')
    assert x['before_lock'] and x['tests']==3360 and x['entries']==240
    for r,s in x['inputs'].items():add(p,BASE/r,s)
    for r,s in x['files'].items():add(p,OUT/'compactopen'/r,s)
    for sub in ('hot50','share51'):
        area=W/'runtime'/sub/'check01'
        proof=ev.record(p,area/'complete.json')
        assert proof['matched_per_interpreter'] and proof['public_match'] and not proof['internal_differences']
        ref=ev.record(p,area/'start.json',proof['start'])
        for name,k in ref['files'].items():add(p,W/name,k)
        assert set(proof['counts'])=={'3.10.11','3.12.14'}
        assert len(set(proof['files'].values()))==1
        for name,k in proof['files'].items():add(p,area/name,k)
        for q in proof['counts'].values():
            assert q['pairs']>=153 and q['perturbed']>=52
            if sub=='hot50':assert q['expect']==10013 and q['gates']==2340 and q['candidates']==1061
            else:assert q['channels']==131480 and q['resets']==224
    m=read(CLIENT/'manifest.json')
    assert m['technical_only'] and m['frozen_technical']['zip']==TECH and m['frozen_technical']['receipt']==RECEIPT
    assert set(m['changed'])==DELTA and set(m['issue_delta'])==ev.MUTABLE
    for root,names in ((W,m['references']),(CLIENT,m['controls'])):
        for name,k in names.items():add(p,root/name,k)
    v=read(CLIENT/'admissions.json')
    assert v['manifest']==sha(CLIENT/'manifest.json') and v['rejected']==60 and v['unexpected']==0
    assert all(v[k]==0 for k in ['client_runs','product_runs','network','executable_runs','pytest_runs','measurements'])
    assert not (v['proves_functionality'] or v['proves_native'] or v['proves_quality'])
    return v
def technical(p):
    material(p)
    parent,old,cfg,prior,sig=ev.anchor(p,'R45',METHOD)
    meta=read(L48/'selected.json')
    assert meta['checked'] and meta['deterministic'] and meta['reserve_pass'] and meta['mode']=='L48' and meta['placement']=='full'
    assert meta['sha256']==TECH and meta['receipt']==RECEIPT and meta['headroom']==5416
    assert meta['count']==86 and meta['bytes']==594584 and set(meta['changed'])==DELTA
    ev.shell(read(L48/'full/L48-streams.json'))
    for j in (1,2):
        block=ev.record(p,L48/f'rebuild-{j}.json','b68ccb600a565df78a37ab06237c4dc9c7092668f4fdeb6a61fb89735262c0a5')
        assert block['sha256']==TECH
    standard=L48/'full/XGP-196/L48/standard'
    rep=ev.record(p,standard/'receipt.json',RECEIPT)
    assert rep['demo'] and rep['identical_rebuild'] and rep['zip']==TECH
    layer=rep['l48']
    assert layer['source_mode']=='L47' and layer['share']=='full' and layer['linked_plugin']
    assert layer['reference']==prior['zip_sha256'] and layer['reused']==78
    assert set(layer['compressed'])==DELTA
    for table in ['implementation','proof']:
        for name,h in layer[table].items():add(p,W/'runtime'/name,h)
    z=standard/'spanver-0.4.1.zip'
    add(p,z,TECH)
    files,active,info=envelope(z,TECH)
    assert old.keys()==files.keys() and {n for n in old if old[n]!=files[n]}==DELTA
    assert cfg==active and active['name']=='TECH-'+METHOD
    assert all(prior[k]==info[k] for k in ('model_resource','model_decoded','model_json','plugin_model','theta','calibration','short','long','recipe'))
    assert H(files['spanver/entry63.py'])==meta['entry63']=='0d7592e8587bf032b47f17b1ce4da6df03067d9269f3daa6ba0c8214482d0bca'
    assert H(files['spanver/runtime64.z'])==parent['engineering']['resource']==layer['table']
    assert H(files['spanver/plugin64.py'])==meta['plugin'] and info['product']==meta['product']
    for name,h in layer['body_sha256'].items():assert H(files[name][16:])==h
    s=layer['sv26']
    v='spanver/ranker_weights_v26.zlib'
    assert (H(old[v]),H(files[v]))==(s['input'],s['output'])
    assert H(files['spanver/tree_model.py'])==s['decoder']
    assert H(zlib.decompress(old[v]))==s['raw'] and [len(b[v]) for b in [old,files]]==[64149,48588]
    t=read(W/'runtime/light48/v26-results/first/complete.json')
    assert [x['python'] for x in t['checks']]==['3.10.11','3.12.14']
    assert t['control']==s
    for y in t['checks']:
        assert y['bytes']==176468 and y['sha']==s['raw'] and y['compressed_identical']
        assert [y[k] for k in ('trees','vertices','predict','damaged_common','damaged_v2')]==[400,9536,34,8,15]
    return parent,meta,info
def folds(p,h):
    parent,meta,info=technical(p)
    tech=portable(p,METHOD,'technical',RUN,True)
    assert tech['zip_sha256']==TECH and tech['weights']==parent['configuration']['full']
    assert tech['portable']==h and tech['envelope']==info['model_decoded']
    initial=ev.record(p,D/'portable/techgp02/complete.json')
    got=ev.record(p,D/'portable'/RUN/'complete.json',h)
    for key in ('source_model','source_sha','train_only','rehearsal','n_calls_per_runtime','full_fit_not_loaded',
                   'tokens_per_runtime','features_per_runtime','configs','reports'):
        assert initial[key]==got[key],key
    assert all(v=='6785a97c407b1a3a727c4cb43bec924fd5dab3b6cd1d422167b188d4d2f2dea7' for v in got['reports'].values())
    return dict(parent_digest=digest(parent),model=info,original=sha(D/'portable/techgp02/complete.json'),
        technical=h,comparison=sha(D/'portable/officialgo01/complete.json'),reports=got['reports'],
        transfers=len(got['reports'])*got['n_calls_per_runtime'])
if __name__=='__main__':
    op,*args=sys.argv[1:];p={}
    if op=='inspect':
        print('Integrity',technical(p)[2]['zip_sha256'],len(p))
    elif op=='folds':
        h,label=args
        assert re.fullmatch('[a-z0-9]+',label)
        report=folds(p,h);recheck(p)
        print('L47 == L48',report['transfers'],len(p),write_json(ADMIT/(label+'.json'),dict(pinned=p,report=report)))
    else:raise ValueError('invalid operation')
