"""Pure local, unlabelled text pairs to fixed compact product responses (CPython 3.10)."""
from pathlib import Path
import sys,os,json,hashlib,math,time
def deny_network(e,args):
    if e.startswith('socket.') or e in ('os.system','subprocess.Popen','os.spawn'):
        raise PermissionError('local worker only')
sys.addaudithook(deny_network)
base=Path.cwd().resolve()
sys.path.insert(0,str(base))
import spanver
from spanver import product
assert Path(product.__file__).resolve().parent==base/'spanver'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
def main():
    cmd,tag=sys.argv[1:]
    assert cmd in ('mixtures','complete','probes','semantic','equivalence')
    rows=json.load(sys.stdin)
    assert len(rows) and all(len(r)==2 and all(type(x) is str for x in r) for r in rows)
    observed=[]
    for a,d in rows:
        tic=time.perf_counter_ns()
        r=product.verify(a,d,backend='compact')
        ns=time.perf_counter_ns()-tic
        meta=r['meta']
        if tag!='legacy':assert meta['method']==tag
        if cmd=='mixtures':
            observed.append([r['ai_share'],meta['ai_share_raw'],meta['ai_share_validation_accepted'],
                meta['ai_share_calibrated'],meta['ai_authorship_verified'],meta['ai_share_signal_schema']])
        elif cmd=='probes':observed.append(r['spans'])
        else:
            if cmd!='semantic':meta.pop('elapsed_ms',None)
            observed.append(r)
    data=dict(version=spanver.__version__,python=sys.version.split()[0],method=tag,count=len(rows),records=observed)
    sys.stdout.buffer.write(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8'))
if __name__=='__main__':main()
