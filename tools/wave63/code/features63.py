"""Optional model path, in isolation, with a fully hashed local installation."""
from service63 import *
import opt363
import ctypes
def allocation(files):
    totals=0
    for p in files:
        totals+=p.stat().st_size
    return totals
def check_storage(info,z,folder,inputs):
    f=ctypes.c_uint32
    spc,bps,free,total=[f() for _ in range(4)]
    assert ctypes.windll.kernel32.GetDiskFreeSpaceW(str(RUN.anchor),ctypes.byref(spc),ctypes.byref(bps),ctypes.byref(free),ctypes.byref(total))
    chunk=spc.value*bps.value
    roster=read(RUN/'optional/files.json')
    def numbers(files):
        sizes=[p.stat().st_size for p in files]
        return dict(count=len(sizes),logical=sum(sizes),cluster_roundup=sum((n+chunk-1)//chunk*chunk for n in sizes))
    sizes={'archive':numbers([z]),'executable':numbers([EXE]),
        'unpacked':numbers([p for p in folder.rglob('*') if p.is_file()])}
    for key,root in zip(('runtime','model'),inputs):
        inventory={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
        assert inventory==set(roster[key])
        sizes[key]=numbers([root/n for n in roster[key]])
    original=read(PUBLISH)
    assert sum(c['logical'] for c in sizes.values())==original['plus_optional']
    all_parts=sum(c['cluster_roundup'] for c in sizes.values())
    primary=sum(sizes[k]['cluster_roundup'] for k in ['archive','unpacked','executable'])
    return dict(parts=sizes,cluster=chunk,logical_compact=original['base_all_bytes'],logical_with_weights=original['plus_optional'],
       cluster_roundup_excluding_metadata=all_parts,compact_roundup=primary,
       basic_under_100000000=primary<=100000000,with_weights_under_1500000000=all_parts<=1500000000)
def verify(folder,scratch,inputs):
    layers,weights,_=inputs
    cmd=command(folder,'zip312',layers)
    extra=['--backend','model','--weights',str(weights)]
    cliout,stats=invoke(cmd,[*args(A,D),*extra],scratch)
    def check(r):
        assert r['meta']['backend']=='ensemble' and r['meta']['weights_key']=='0c9bc782f0395f43'
        assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1
        assert all(0<=s['start']<=s['end']<len(A) and 0<=s['confidence']<=1 for s in r['spans'])
        return digest(stable(r))
    c=check(cliout)
    # Let the existing CLI parse the ordinary serve arguments and model controls.
    scmd=cmd.copy()
    i=scmd.index('-c')+1
    before="sys.argv[0]='spanver';"
    assert scmd[i].count(before)==1
    scmd[i]=scmd[i].replace(before,"sys.argv.extend("+repr(extra)+");"+before)
    with loopback(scmd,scratch,'model') as mem:
        assert request('GET','/health',200)==dict(status='ok',service='spanver',backend='model')
        assert request('GET','/',200)==PAGE
        remote=post(A,D)
        h=check(remote)
        peak=mem()
    return dict(cli=c,http=h,all_except_elapsed=(c==h),spans_equal=cliout['spans']==remote['spans'],
           ai_share_equal=cliout['ai_share']==remote['ai_share'],risk_equal=cliout['answer_risk']==remote['answer_risk'],
           cli_process=stats,server=peak,bundle=cliout['meta']['weights_key'],backend='ensemble')
def run():
    proof,info,z,folder=identity('features63')
    base=OP/'optional'
    inputs=deploy_optional()
    start=base/'start.json'
    registered(start,dict(proof,service=sha(CODE/'service63.py'),old=sha(CODE/'opt363.py'),probe=sha(CODE/'optworker363.py'),
         resources=sha(RUN/'optional/files.json'),runtime_deps=sha(RUN/'optional/runtime.json')))
    storage=check_storage(info,z,folder,inputs)
    lock(base/'size.json',storage)
    print('Storage',storage,flush=True)
    result=opt363.check(folder,'release',inputs)
    print('Model features',result['result']['backend'],result['result']['versions'],now(),flush=True)
    record=base/'completed.json'
    if not record.exists():
        calls=verify(folder,base,inputs)
        lock(record,dict(utc=now(),start=sha(start),control=sha(RUN/'optional/release.json'),calls=calls,size=sha(base/'size.json')))
    data=registered(record,dict(start=sha(start)))
    print('Model CLI and API',data['calls'],flush=True)
if __name__=='__main__':run()
