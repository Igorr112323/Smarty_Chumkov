"""Cross-check the two independently staged artifacts before any public validation."""
from qpaths64 import *
from sealinputs64 import add,recheck
import issued52c as issuer
import release_evidence45 as legacy
import synthetic48c as synthetic
import guard45
PINS={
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
  "qualification/admit52/fold48a.json": "8b901569520dc4104bc8cf0cc8b306124428e4f47e0bc0338fc0c62e76714e79",
  "regression48/run8.py": "00fd81b276378f1607e153ba7f072c2b77eed83f480a8400c6f29b5ac6ab2adc",
  "regression48/manifest8.json": "69b95f05a668352ea09b2ee4f9d265ff14fc97fd70501c4d2587621b8461bef5",
  "regression48/admissions8.json": "4886552f789ff36ad24220d6a691350b8f5a2634c4f24141409ded3c7fdabb3b",
  "clients48/gate48.py": "0ee0addb0906d5027542c730d63c364d65abf388ff0c699325b396ad126d22d9",
  "clients48/manifest.json": "2e8d0a90666d72dd515278d4a8ed98410249b778dedccb9f0e82fed2705ada85",
  "clients48/admissions.json": "3dba6b9cffe1bcc5e80849c9543d2437723d19786a49b81ff846f580056b4c9c",
  "clientsnext/manifest.json": "a443b7a6a3fd9ac9c122078e3f654b198c4b911380c16e5ceca35ed1009dfd21",
  "clientsnext/next.json": "1019cf8238f24feeab99a47e5eb49aa5c50079f99dd60fd3d966bab1f8dac0ea",
  "runtime/release45/control-b/inputs/XGO-5.json": "3db89f9df09104756988f2b03b08ab92b71015e47777eb60ed6a14b8be0f5c82",
  "qualification/freeze/join52/plan.md": "1393f5f82a23d8cd29ad27d0a72ce3f702bed0f7bb3adc4985bc7081de8bd730",
  "qualification/freeze/join52/registration.json": "f4dfb8306d33042aea2271e3fc385b17665d758a0032a0d9c21ca69b13987a9d",
  "runtime/release52/repair52c.md": "10f0045612b7cf036a16ad462f57d82ddf77331fd0e27b27344958107fb2e8d0",
  "runtime/release52/release52c.py": "95b89b1826a311e64d716e12582799457bc0c814ed7770b966efc91db44ee16d",
  "qualification/issued52c.py": "f70cb30341cd3ccef16a8fcd06a3c0f020c1ea8f2ba2dcbdd236e3c1de711f4f",
  "qualification/seal64.py": "ba162ff1fdeaca73b505779a74e1989efb6a4eb1d8fb3da3f2e6f4bc5f6c7ff3",
  "qualification/port48/registration.json": "acfbcd9de1a17c7e94c330d21807d03aabcd8aa7a9e08de5a3110b3da51ae6fe",
  "qualification/speed48/registration.json": "871f81b43dfbf5f02b58d7e9b69d7d9f6a96f6c31ff60739258366899f552b53",
  "qualification/release_evidence52.py": "2ee0bc29c3fce37260fc8dd4350ab1fdd64683f3ac92a625f1bd47bfe5b199b2",
  "runtime/release52/PROOF52.json": "ac48ca1a2561369e348661af22c4bd55374c0a94597ef054cdf31d03b9485ed8",
  "runtime/release52/SHA256SUMS": "d3cf8057fb37e65b495a1cacc91e63550875777e305cb7ebacae48ba26c1afd5",
  "runtime/native53/times01/decision.json": "5c34ef9dd47d5410d67d085a4a01acff38d378974f4e4efd0f042a9cee9c166a",
  "runtime/native53/SHA256SUMS": "3b67021ef7fb26322d2051538215133c1cd41400e321cbc84ce7b7f47ea22713",
  "review/closing64/aggregate64.py": "6fd87bb28f678fed26ee61a2d4259143bb880d6b0f3d9d57c4ea30b5736197af",
  "review/closing64/registration.json": "630cd3681b7de7da2e0db1c9feed38f60cbd2cef121392a2a438ed8eaa67d5ff",
  "review/status-311310.json": "e0a8799ae00ee155745833b6ac5d2da150aa45cf351ea7eeff9410ed1503eeb0",
  "clients48/HANDOFF.md": "61eb851bdfca3118b2f515603a0c01efc850cb92f32456c596fd38670e4ec160",
  "regression48/HANDOFF.md": "90445a964e5d36c9acedb751eee043a5d870de05b69e572eb012f47dd0c70417",
  "qualification/admit52/issued-exe.json": "8852ea870381a5f1f5b0da383570cc13a8a0adbc88a51a636fe766598153cbdb",
  "qualification/speed48/plan.md": "2ff3b19b91926c75f863512d91e98891e7056bf7fdc206723d34c6b468dd1236",
  "qualification/speed48/repair-link.md": "42632598349860eadd4a8265187b901a8b830884989ad8a0c898feda1078bff2",
  "qualification/speed48/repair.md": "671719c201efa41c3a997ebac86ceec58e05bbdf4fbf5702b016c174f013642c"
}
def catalogue(p,folder,base,count):
    entries={}
    for line in (folder/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        h,k=line.split('  ',1)
        assert re.fullmatch('[a-f0-9]{64}',h) and k not in entries
        entries[k]=h
        if base==W or '/' not in k or k.endswith(('/start.json','/complete.json')) or k.startswith('times01/'):
            add(p,base/k,h)
    assert len(entries)==count
    return entries
def prepare(p):
    guard45.fresh()
    add(p,Path(__file__).resolve())
    for n,h in PINS.items():add(p,W/n,h)
    j=D/'freeze/join52'
    assert sha(j/'plan.md')==read(j/'registration.json')['plan']
    for group in (D/'port48',D/'speed48',W/'clients48',W/'regression48',W/'review/closing64'):
        for f in sorted(group.iterdir()):
            if f.is_file() and f.suffix in ('.md','.json','.py','.txt','.csv'):add(p,f)
    for f in ('synthetic48.py','synthetic48b.py','synthetic48c.py','qfold47b.py','issued52.py','issued52c.py'):
        add(p,D/f)
    for n in ['account64.py','panel64.template.html','QUANTILES.md','quantile-evidence.json']:
        add(p,W/'review'/n)
    r=W/'runtime/release52'
    assert catalogue(p,r,W,102)==read(r/'PROOF52.json')
    n=W/'runtime/native53'
    catalogue(p,n,n,249)
    decision=read(n/'times01/decision.json')
    assert not decision['technical_time_gate'] and not decision['acceptance'] and not decision['failures']
    timing=synthetic.engineering(p,'a412fb06f2a865f4b3ecfd486bae03a2a0c292fbc3afaec3c65703b34eb11fbb')
    assert timing['acceptance'] is False
    issuer.primary(p)
    for phase in ('zip','exe'):
        proof=legacy.record(p,D/'admit52'/('issued-'+phase+'.json'))
        assert proof['preliminary'] and proof['build']['input_sha256']==issuer.SOURCE
        for k,v in proof['inputs'].items():add(p,BASE/k,v)
    c=W/'clients48';r=W/'regression48'
    cm=read(c/'manifest.json');ca=read(c/'admissions.json')
    rm=read(r/'manifest8.json');ra=read(r/'admissions8.json')
    assert ca['manifest']==sha(c/'manifest.json') and cm['revision']==ca['revision']=='C64.3'
    assert ca['rejected']==len(ca['negative'])==60 and not ca['unexpected']
    assert all(x['rejected'] and x['expected']==x['observed'] for x in ca['negative'])
    assert not ca['client_runs'] and not ca['executable_runs'] and not ca['product_runs']
    assert rm['revision']==ra['revision']=='R64.8' and ra['manifest']==sha(r/'manifest8.json')
    assert rm['nodes']==read(W/'regression/manifest7.json')['nodes'] and len(rm['nodes'])==70
    assert ra['totals']==dict(negative_rejected=141,technical_passed=2,unexpected=0)
    assert ra['cache_count']==4 and ra['restored_body_count']==2
    assert not ra['product_executions'] and not ra['pytest_runs'] and not ra['client_runs']
    assert ra['issuer']=={'L46':'R45','L48':'R52'}
    assert ra['issuer_bindings']=={'L46':PINS['runtime/release45/control-b/inputs/XGO-5.json'],'L48':issuer.SOURCE}
    for home,items,num in [(c,cm['controls'],12),(W,cm['references'],77),(r,rm['local'],17),(W/'regression',rm['controls'],54)]:
        assert len(items)==num
        for n,h in items.items():add(p,home/n,h)
    return dict(regression=sha(r/'manifest8.json'),controller=sha(r/'run8.py'),controls=ra['totals'],cache=4,
         client=sha(c/'manifest.json'),preflight=sha(c/'gate48.py'),client_refusals=60,
         registered_inputs=ra['issuer_bindings'],old_native_attempt='preserved-manifest-KeyError',native_copies=4,
         rejected_engineering_source=sha(W/'runtime/native53/times01/decision.json'),technical_timer=timing,
         pilot_engineer_only=True)
def apply(cfg):
    p=cfg['pinned']
    status=prepare(p)
    assert cfg['procedures']['clients']==PINS['clientsnext/manifest.json']
    for entry in cfg['products']:
        phase=entry['mode']
        assert status['registered_inputs'][phase]==entry['input_sha256']
    trusted=read(D/'admit52/issued-exe.json')['build']
    assert all(cfg['products'][0][k]==v for k,v in trusted.items())
    cfg['release_controls']=status
    print('R64.8, C64.3, C64.2, R52 exe, R45 ZIP, original clients, BIND',len(p),flush=True)
if __name__=='__main__':
    assert sys.argv[1:]==['check']
    p={};data=prepare(p);recheck(p)
    print('Linked',len(p),data['controls'],data['client_refusals'],flush=True)
