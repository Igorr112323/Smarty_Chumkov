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
PLAN='9ad2b174dd5ebc1d696762b4f24dee9108d73819d2de54f62a53f9ed5c9ba2b8'
REG='9a6286320643ad7b7464dfa998a5735bb502551eb3411135afc40966993b22cb'
PIN={
  "lazy2build65.py": "98cedabc2a7cae9cb3dfafed74f3195e61d2899448ccd58d786cf6088d0871b5",
  "lazy65.py": "6093cc62c8e23731a6ae9848acd5b0427691edfce37761d30f47de64f0cfd29a",
  "gpbuild65.py": "d8d4da99e3ff61f41f5773a5210c0b6cb3644c9472f443be777336506b582db7",
  "lean/lean65.py": "f14ef18a2ea48d916997167801542326f5e468b8fd7f3f6c44969f01104555ea",
  "lean/check65d.py": "a40cc8ba381fff10991980ee8ebf5212095e63d9ea01f112ec3b084f0288bc0d",
  "lean/plan.md": "c94a9430149ed33012f69049d49590145fc8b6d2cb78f2842e14f85e8200218b",
  "lazy2/l2/copy-1/receipt.json": "018c430685d0790da7f0cbd6dd2c2c33b8260694962ab38f88caf8e20d48dcc7",
  "lazy2/l2/copy-1/members.json": "fefed6e069c88043e6a5b7f5a6b74864f2b6a299621d47a0015b1ecaa92c3907",
  "lazy2/l2/copy-1/spanver-0.2.3+rule53.zip": "ce00be0be113c0961d8b72c4bb7e1d9000102f418b41aea1d3b81eed8fd1fb67"
}
def need(ok,msg):
    if not ok:raise ValueError('L3.1 '+msg)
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
    need(HERE==Path('F:/Smarty_Chumkov_work/work/w65/lean3') and TMP.resolve()==TMP and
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
