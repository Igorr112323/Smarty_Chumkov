"""Isolated, read-only audit of the registered technical L2 inputs."""
from pathlib import Path
import hashlib,json,os,re,sys
HERE=Path.cwd().resolve()
W=HERE.parent
BASE=Path(sys.base_prefix).resolve()
SRC='lazy2/l2/copy-1'
TECH=W/SRC
TMP=HERE/'scratch'
PREV=TECH/'expanded'
PLAN='b77bec15e972329d119b42ecd791e24ae6d533c03790c7a6e45c1144e7c740bb'
REG='240a28537d2a922c8b9eb9d3a8ecbc7c1ebe3cf34d71ebe12d18dff1dd19efbb'
PIN={
  "lean3/stage3.py": "f792c4ecabcedd225c29c32cf2c137a82a6e7f0c13a51d9e3229a0f6a92daa2e",
  "lean3/stage3v2.py": "1eb5ae9bf4dd4518a4026a35e051c9eab2d114a361ebd6f318a536a279fb63d4",
  "lean3/plan.md": "9ad2b174dd5ebc1d696762b4f24dee9108d73819d2de54f62a53f9ed5c9ba2b8",
  "lean3/registration.json": "9a6286320643ad7b7464dfa998a5735bb502551eb3411135afc40966993b22cb",
  "lean3/plan-v1.md": "9f9841dc6dc7a9411a4046430037b373ad37afd536ab4e1e0d2ffb29fc947da9",
  "lean3/plan-v2.md": "7653b72d27e6d8b0c944b775813d84c09d8a7d4ec96f3cc94d014bb47688d507",
  "lean3/cases3.py": "6282eacfd78762d1d93f6522e615acac3149f2f4a413b8d220ffdc41f90a5a83",
  "lean3/check3v2.py": "be4195a7f8dfbf3ac8bf59140e73bc6ac20a266856989abd476394c22d4b6a7e",
  "lean3/census3b.py": "ca680a0072d151a88d6fe2b88b4f496e94ef15409ef1827671ddf9f7f5786889",
  "lean3/prepare3v2.py": "b7c21a97854a9a49fce44f25679a97da9e5bb49e452bd73c6bc1b7d3f0ca5af9",
  "lean3/checks-v2-310.json": "7a24f7a046125ac0d22960165ac2165c53f62eb8843ecf799ce49672e8e541a8",
  "lean3/checks-v2-312.json": "2f132de5b09fef1a7f49af65801cf826b2b71940b804b5395296c854a42f3e01",
  "lean3/profile-v2-310.json": "3ab955875b5ee519308cc134f144e422b9cf3c6b6f135cecc131d942435087f4",
  "lean3/README.md": "39557dc7886679eac8152b90effa43aad0b318975efd4a3374a85b123110fe73",
  "lean3/SHA256SUMS.txt": "0d1d5681d71738563e39f5c4997cce9432f95aa77769f7dd6c122075dae46398",
  "lazy2build65.py": "98cedabc2a7cae9cb3dfafed74f3195e61d2899448ccd58d786cf6088d0871b5",
  "lazy2/l2/copy-1/receipt.json": "018c430685d0790da7f0cbd6dd2c2c33b8260694962ab38f88caf8e20d48dcc7",
  "lazy2/l2/copy-1/members.json": "fefed6e069c88043e6a5b7f5a6b74864f2b6a299621d47a0015b1ecaa92c3907",
  "lazy2/l2/copy-1/spanver-0.2.3+rule53.zip": "ce00be0be113c0961d8b72c4bb7e1d9000102f418b41aea1d3b81eed8fd1fb67",
  "native/payload65b.py": "f677794966def92a7c6e7ba26be0a3beb574eafc20625df577af3c9b2cf11a34",
  "native/source65.py": "7b3d897a4a34f7493a30ba6a13e37d8ddb989b41dc16b0b2cbbedace3fa99c9c",
  "cached65.py": "2c4ffffab3c5c6d11b1dac85221114007897ee7700213bbe28444e22f1e250fe",
  "stage65.py": "feee7f8e6a795a5806cecc1f0bfefcfb8e6a5b51c848012067e5f52ba38460e9",
  "timing/binding65b.py": "21a3b02f493541030e68fd02281cb9805967425e66f0a6460df7e49162fab0dd",
  "clients/c653/integrity65.py": "59f8a89a1eaa345399d9ae469b1bc3a3fa97062e14f6796dd5920afe0f759d9b",
  "shipchild65.py": "ea5d61cabcbdbde2fff80ba8c3805084a5595528a4a9b6f4cc57e1f22eb12cfe",
  "clients/c653/probe65.py": "30ebc8aac9bcada5a35300778a84cac34e50c5a53acd503c13984d3ba21352e8"
}
def need(ok,msg):
    if not ok:raise ValueError('L4.1 '+msg)
def H(raw):return hashlib.sha256(raw).hexdigest()
def js(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def canonical(obj):return H(js(obj))
def trusted(p,d):
    need(p.resolve()==p and p.stat().st_nlink==1,'plain file '+p.name)
    raw=p.read_bytes()
    need(H(raw)==d,'digest '+p.name)
    return raw
def origin(location,receipt_sha,members_sha):
    folder=location/'expanded'
    need(location.parent.name =='l2','technical stage')
    def read_exact(p,sha):
        need(p.resolve()==p and p.stat().st_nlink==1,'plain input')
        raw=p.read_bytes()
        need(hashlib.sha256(raw).hexdigest()==sha,'changed input '+p.name)
        return raw
    data=json.loads(read_exact(location/'receipt.json',receipt_sha))
    need(data['members']==members_sha,'receipt binds members')
    manifest=json.loads(read_exact(location/'members.json',members_sha))
    need(len(manifest)==data['files'] and manifest['SHA256SUMS.txt']==data['manifest'],'membership')
    need(all(name in ('README.txt','SHA256SUMS.txt') or (re.fullmatch(r'spanver/(?:(?:lt|_rules53)/)?[\w-]+[.](py|json|zlib)',name)
                     and not name.endswith('splits.json')) for name in manifest),'technical package names')
    files={k:read_exact(folder/k,v) for k,v in manifest.items()}
    listing=''.join(d+'  '+n+'\n' for n,d in sorted(manifest.items()) if n!='SHA256SUMS.txt').encode()
    need(listing==files['SHA256SUMS.txt'],'embedded manifest')
    return files,data

def verified():
    need(HERE==Path('F:/Smarty_Chumkov_work/work/w65/lean4') and TMP.resolve()==TMP and
         all(Path(os.environ[v]).resolve()==TMP for v in ('TMP','TEMP','TMPDIR','APPDATA','LOCALAPPDATA')),'root')
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,'flags')
    need(sys.version_info[:3] in ((3,10,11),(3,12,14)),'runtime')
    trusted(HERE/'plan.md',PLAN)
    reg=json.loads(trusted(HERE/'registration.json',REG))
    need(reg['plan']==PLAN and dict(row.rsplit(' ',1) for row in reg['inputs'])==PIN,'plan')
    for k,d in PIN.items():trusted(W/k,d)
    files,data=origin(TECH,PIN[SRC+'/receipt.json'],PIN[SRC+'/members.json'])
    need(data['zip']==PIN[SRC+'/spanver-0.2.3+rule53.zip'],'technical zip')
    files.pop('SHA256SUMS.txt')
    return files,data['recipe']
PERMITTED=set()
def offline(event,args):
    if event in ('socket.bind','socket.connect','socket.sendto','socket.getaddrinfo','socket.gethostbyname','socket.gethostbyaddr',
                 'os.system','os.posix_spawn','os.spawn','os.exec','os.startfile','subprocess.Popen'):
        raise PermissionError('offline')
    if event=='open' and not isinstance(args[0],int):
        name=Path(os.fsdecode(args[0])).resolve()
        writing=args[2]&(os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC)
        if writing:
            raise PermissionError('test is read-only')
        if name in PERMITTED:return
        if name.is_relative_to(BASE) or name.is_relative_to(HERE):return
        raise PermissionError('outside technical release')

def isolate(root,src):
    need(root.resolve()==root and (root==PREV or root.is_relative_to(TMP)),'source root')
    for k,v in src.items():
        trusted(root/k,H(v))
        PERMITTED.add(root/k)
    sys.addaudithook(offline)
    sys.path.insert(0,str(root))
def clear_app():
    for n in list(sys.modules):
        if n=='spanver' or n.startswith('spanver.'):sys.modules.pop(n)

def current():
    f,m=verified()
    sys.path.insert(0,str(W/'lean3'))
    import stage3v2
    sys.path.pop(0)
    need(Path(stage3v2.__file__).resolve()==W/'lean3/stage3v2.py','V2 caller')
    result,meta=stage3v2.apply(f,m)
    need(meta['lean3']==json.loads((W/'lean3/checks-v2-310.json').read_bytes())['stage'] | {
        'changes':meta['lean3']['changes'],'literal':meta['lean3']['literal'],'prior':meta['lean3']['prior'],
        'adapter':meta['lean3']['adapter']},'earlier build')
    for abi in ('310','312'):
        note=json.loads((W/('lean3/checks-v2-'+abi+'.json')).read_bytes())
        need(note['source']==meta['lean3']['changes'],'earlier delta')
    return result,meta
