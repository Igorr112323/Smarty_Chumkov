"""R64.8 source identity. Verify all inherited scripts before importing any local verifier."""
import sys,os,json,hashlib,stat,ast,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parent
REG=W/'regression'
CLI=W/'clients48'
BASE=W.parents[1]
PREVIOUS='c794bf06a36528a1ea4d9572058aeb4ce9625f2297b8f87625a0a03ed07c2c93'
HISTORY='d048f27d8e5fc3d0fd64f501550b2762d5f029560916713c2feaf1342b673cb6'
CLIENT='0ee0addb0906d5027542c730d63c364d65abf388ff0c699325b396ad126d22d9'
CLIENT_M='2e8d0a90666d72dd515278d4a8ed98410249b778dedccb9f0e82fed2705ada85'
CLIENT_A='3dba6b9cffe1bcc5e80849c9543d2437723d19786a49b81ff846f580056b4c9c'
PLAN='78ac982cb85ce94a3f166b2c3360ad0c61c5ee75807925e37b66da1931036e6f'
START='df6af775fe421953e897b2b0640f3a8eb25e45421682f888df8562c2b631faf5'
PY310='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
PY312='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
ORIGIN='dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0'
BUILDER='a59697667b0858763c0273808862dc74acd5d3c35fc2cf4e5ec3658bda93492b'
NATIVE={
    'work/w64/runtime/release52/plan.md':'ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762',
    'work/w64/runtime/release52/nativebuild52.py':BUILDER,
    'work/w63/code/nativebuild63.py':ORIGIN,
    'work/repo/tools/exe_entry.py':'1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37',
    'work/w64/runtime/light48/audit01/summary.json':'bfccefdd81a9597a9886a3f181f41ae29b8fc53fd0d5d380418cb178db4586d8',
    'work/w64/runtime/light48/audit01/edges/edge.json':'728b47346064cb39d95fad22125be43f1c213b924a897985f8e741a0a360665a'}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def js(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def need(v,msg):
    if not v:raise ValueError(msg)
def checked(p,digest=None):
    need(p.is_absolute() and p.is_relative_to(BASE) and p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'script_file')
    cursor=p
    while cursor!=BASE.parent:
        need(not cursor.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,'reparse')
        cursor=cursor.parent
    raw=p.read_bytes()
    need(digest is None or digest==sha(raw),'script_sha_'+p.name)
    return raw
def old_materials():
    need(os.name=='nt' and __debug__ and sys.version_info[:3]==(3,12,14) and sys.flags.isolated and sys.flags.no_site
         and sys.flags.utf8_mode and sys.dont_write_bytecode,'windows')
    need(HERE==Path('F:/Smarty_Chumkov_work/work/w64/regression48'),'location')
    need(sha(Path(sys.executable).read_bytes())==PY312 and Path(os.environ['PY10'])==BASE/'resources/build310/tools/python.exe','interpreter')
    checked(Path(os.environ['PY10']),PY310)
    checked(HERE/'plan.md',PLAN)
    reg=json.loads(checked(HERE/'registration.json',START))
    need(reg['plan']==PLAN and reg['previous']==PREVIOUS and reg['protocol']=='R64.8','registration')
    raw=json.loads(checked(REG/'manifest7.json',PREVIOUS))
    report=json.loads(checked(REG/'admissions7.json',HISTORY))
    need(report['manifest']==PREVIOUS and report['totals']=={'technical_passed':2,'negative_rejected':132,'unexpected':0},'history')
    for name,h in raw['controls'].items():checked(REG/name,h)
    for folder in (REG,CLI,HERE,W/'clientsnext'):
        need(folder.resolve()==folder and not (folder/'__pycache__').exists(),'inherited_cache')
    need({p.name for p in (REG/'pep3').iterdir()}=={'byte64.py'},'compiler_directory')
    checked(CLI/'gate48.py',CLIENT)
    manifest=json.loads(checked(CLI/'manifest.json',CLIENT_M))
    checked(CLI/'admissions.json',CLIENT_A)
    for name,h in manifest['controls'].items():checked(CLI/name,h)
    for rel,digest in NATIVE.items():checked(BASE/rel,digest)
    original=checked(BASE/'work/w63/code/nativebuild63.py',ORIGIN)
    latest=checked(W/'runtime/release52/nativebuild52.py',BUILDER)
    marker=b"'--collect-data','spanver'"
    need(original.count(marker)==1 and original.replace(marker,marker+b",'--hidden-import','spanver.plugin64'")==latest,'native_difference')
    return raw
def load():
    old=old_materials()
    sys.path[:0]=[str(REG),str(CLI)]
    import run7,gate48
    need(Path(run7.__file__)==REG/'run7.py' and Path(gate48.__file__)==CLI/'gate48.py','approved_programs')
    updated=run7.prepare()
    need(run7.encode(updated)==js(old) and sha(js(updated))==PREVIOUS,'historic_manifest')
    return old
def write(name,payload):
    need(re.fullmatch(r'[a-z][a-z0-9_-]*\.json',name) and HERE.resolve()==HERE,'output_path')
    data=js(payload)
    p=HERE/name
    with p.open('xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    checked(p,sha(data))
    return sha(data)
