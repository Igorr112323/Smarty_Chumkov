"""Pre-data registration. No generator or application import or child process."""
from pathlib import Path
import os,sys,datetime,hashlib,json
P=Path.cwd()
assert P==Path('F:/Smarty_Chumkov_work/work/w65/functional')
reserved=('start.json','result.json','failed.json','internal-groups.json')
def untouched():
    assert not any(os.path.lexists(P/name)for name in reserved)
    assert not any(m=='spanver'or m.startswith('spanver.')for m in sys.modules)
untouched()
def hook(event,args):
    if event.startswith(('socket.','subprocess.'))or event in ('os.exec','os.system','os.spawn','os.startfile'):
        raise RuntimeError('no subprocess')
    if event=='open' and isinstance(args[0],(str,bytes)):
        p=Path(os.fsdecode(args[0]))
        if p.name=='generate65.py' or p.name in reserved or 'diagnostics'in p.parts and p not in {P.parent/'diagnostics'/name for name in ['complete.json','plan.md','README.md','schema-notice.md']}:
            raise RuntimeError('no data')
sys.addaudithook(hook)
def h(raw):return hashlib.sha256(raw).hexdigest()
def raw(p):return (P/p).read_bytes()
def sh(p):return h(raw(p))
def j(p):return json.loads(raw(p))
assert sh('path/initial.json')=='e548ba4336cbdc052d6fc3b8d86d7e6cc741ed43bb094247db6177261550a1ac'
assert all(sh(n)==value for n,value in j('path/initial.json')['files'].items())
assert sh('apply65d.py')=='f356e9ef171c92f8f86f878e4f6a75a8d6d72d9af4659e9a5f7758f55317876d'
assert sh('kernel65d.py')=='5737001128c2ef88a4cde07caf785819478edb46c955c70e29a911d9f46d6fba'
assert raw('apply65d.py')==raw('apply65.py').replace(b'import kernel65 as k',b'import kernel65d as k').replace(b"==HERE/'kernel65.py'",b"==HERE/'kernel65d.py'")
patch=b"""        if name == 'spanver/stage_train.py':
            need(index[name]=='f4238a77cfb4060de1295de5e5ab35cb3b096acc376dd92a75420540b99088ba' and
                 frozen['decision_sha256']=='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd' and
                 frozen['zip_sha256']=='335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024' and
                 frozen['receipt_sha256']=='87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11' and
                 frozen['method']=='rule53-vessel-2','package.pinned_program')
        else:
            check_name(name)"""
assert raw('kernel65d.py')==raw('kernel65.py').replace(b'        check_name(name)',patch)
sys.path.insert(0,str(P))
import apply65d as a
k=a.k
sig='a4da7b5b5f5adcc82d495e354e4f35f354d4cddf95bbb41e9218c16358536360'
frozen,metadata,exes,app,receipt,index=a.authenticate(sig)
assert len(index)==136 and a.RESERVED==('start.json','result.json','internal-groups.json','failed.json')
key='spanver/stage_train.py'
def denied(func,code):
    try:func()
    except k.Block as err:
        assert str(err)==code
    else:raise RuntimeError('failure expected')
denied(lambda:k.check_name(key),'package.path')
for leaf in ['train.py','stage_train.py.bak','stage_train.jsonl','stage_train.csv','Stage_Train.py','data.parquet','../stage_train.py','stage_train.pyd','val.py','protected.py','extra.py']:
    denied(lambda:k.check_name('spanver/'+leaf),'package.path')
box=app.parent
blob=raw(box/k.ARCHIVE)
M=raw(box/'members.json')
R=raw(box/'receipt.json')
for field in ('decision_sha256','method'):
    denied(lambda:k.inspect_bundle({**frozen,field:'b'*64},R,M,blob),'package.pinned_program')
false_index=k.encode({**index,key:'f'*64})
false_receipt=k.encode({**receipt,'members':h(false_index)})
denied(lambda:k.inspect_bundle({**frozen,'receipt_sha256':h(false_receipt)},false_receipt,false_index,blob),'package.pinned_program')
untouched()
record=dict(utc=a.clock(),version='D65-name-v1',status='ready',files={t:sh(t)for t in ['path/plan.md','path/initial.json','path/check.py','path/metadata.py','kernel65d.py','apply65d.py','frozen.json','controller.json']},rejected=15,inventory=len(index),program=index[key],zip=frozen['zip_sha256'],method=frozen['method'],calls=0,started=False)
dest=P/'path/ready.json'
with dest.open('xb')as fd:
    fd.write(k.encode(record))
    fd.flush()
    os.fsync(fd.fileno())
print('Preflight verified',sh(dest),len(index),record['rejected'])
